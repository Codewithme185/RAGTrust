import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import faiss
import numpy as np

from src.semantic_retrieval import SemanticRetriever


class SemanticCacheTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.corpus = self.root / "corpus.jsonl"
        self.corpus.write_text(
            '{"_id":"a","title":"First","text":"body"}\n'
            '{"_id":"b","title":"Second","text":"abstract"}\n', encoding="utf-8"
        )
        self.model = Mock(max_seq_length=256)
        self.model.state_dict.return_value = {}
        self.model.tokenizer.backend_tokenizer.to_str.return_value = "{}"
        self.model.get_embedding_dimension.return_value = 2
        self.model.encode.return_value = np.eye(2, dtype="float32")
        factory = patch("src.semantic_retrieval.SentenceTransformer", return_value=self.model)
        factory.start()
        self.addCleanup(factory.stop)
        self.first = self.open_cache()
        self.model.encode.reset_mock()

    def open_cache(self):
        return SemanticRetriever(self.root, index_dir=self.root)

    def assert_rebuilt(self):
        self.open_cache()
        self.model.encode.assert_called_once()
        self.model.encode.reset_mock()

    def test_hit(self):
        loaded = self.open_cache()
        self.model.encode.assert_not_called()
        self.assertEqual(loaded.documents, ["First body", "Second abstract"])
        np.testing.assert_equal(loaded.index.reconstruct_n(0, 2), np.eye(2))

    def test_changed_body_same_ids(self):
        self.corpus.write_text(self.corpus.read_text().replace("body", "new"))
        self.assert_rebuilt()

    def test_model_settings(self):
        self.model.max_seq_length = 128
        self.assert_rebuilt()
        self.model.tokenizer.backend_tokenizer.to_str.return_value = '{"changed":true}'
        self.assert_rebuilt()

    def test_legacy_and_damaged_files(self):
        self.first.metadata_file.unlink()
        self.assert_rebuilt()
        self.first.metadata_file.write_text("{")
        self.assert_rebuilt()
        self.first.ids_file.write_text('["b","a"]')
        self.assert_rebuilt()
        self.first.index_file.write_bytes(b"corrupt")
        self.assert_rebuilt()

    def test_structure_even_with_matching_checksum(self):
        for index, count in [(faiss.IndexFlatIP(3), 2), (faiss.IndexFlatIP(2), 1),
                             (faiss.IndexFlatL2(2), 2)]:
            index.add(np.ones((count, index.d), dtype="float32"))
            data = faiss.serialize_index(index).tobytes()
            self.first.index_file.write_bytes(data)
            manifest = self.first.metadata_file
            saved = json.loads(manifest.read_text())
            saved["index_sha256"] = hashlib.sha256(data).hexdigest()
            manifest.write_text(json.dumps(saved))
            self.assert_rebuilt()
