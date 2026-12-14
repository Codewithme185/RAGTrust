"""Offline project audit. Requires Microsoft's schemas under outputs/schema."""
import json
from pathlib import Path
from jsonschema import Draft7Validator
from referencing import Registry, Resource

root = Path(__file__).resolve().parents[1]
project = root / "powerbi"
base = "https://developer.microsoft.com/json-schemas/fabric/"
registry = Registry()
for path in (root / "outputs/schema").glob("*.json"):
    schema = json.loads(path.read_bytes())
    uri = schema["$id"]
    resource = Resource.from_contents(schema)
    for key in (uri, uri.replace("schema.embedded", "schema-embedded")):
        registry = registry.with_resource(key, resource)


def check(path, suffix, version=None):
    obj = json.loads(path.read_bytes())
    url = base + suffix + "/schema.json"
    assert obj["$schema"] == url, path
    Draft7Validator(registry.contents(url), registry=registry).validate(obj)
    if version:
        assert obj["version"] == version, path
    checked.add(path.resolve())
    return obj


checked = set()
pbip = check(project/"RAGTrust.pbip", "pbip/pbipProperties/1.0.0", "1.0")
assert len(pbip["artifacts"]) == 1
report = project / pbip["artifacts"][0]["report"]["path"]
assert report == project/"RAGTrust.Report"
pbir = check(report/"definition.pbir", "item/report/definitionProperties/2.0.0", "4.0")
model = (report/pbir["datasetReference"]["byPath"]["path"]).resolve()
assert model == project/"RAGTrust.SemanticModel"
check(model/"definition.pbism", "item/semanticModel/definitionProperties/1.0.0", "1.0")
db = json.loads((model/"model.bim").read_bytes())
assert db["compatibilityLevel"] == 1567 and not (model/"definition").exists()
data = db["model"]
tables = {t["name"]: t for t in data["tables"]}
assert len(tables) == len(data["tables"]) == 9
columns = {(n,c["name"]):c["dataType"] for n,t in tables.items() for c in t["columns"]}
measures = {(n,m["name"]) for n,t in tables.items() for m in t["measures"] if m["expression"]}
assert len(measures) == 27
assert len(data["relationships"]) == 10
for rel in data["relationships"]:
    assert columns[rel["fromTable"],rel["fromColumn"]] == columns[rel["toTable"],rel["toColumn"]]
    assert rel["fromCardinality"] == "many" and rel["toCardinality"] == "one"
    assert rel["crossFilteringBehavior"] == "oneDirection" and rel["isActive"]
parameter, = [e for e in data["expressions"] if e["name"] == "ReportsFolder"]
folder_literal = parameter["expression"].split(" meta ", 1)[0]
assert folder_literal.startswith('"') and folder_literal.endswith('"')
reports = Path(folder_literal[1:-1])
if reports == Path("C:/RAGTrust/reports"):
    print("Template ReportsFolder detected. Checking local exports only. Set ReportsFolder before Desktop refresh.")
    reports = root / "reports"
assert reports.is_absolute() and reports.resolve() == (root/"reports").resolve(), reports
for name, table in tables.items():
    part, = table["partitions"]
    assert part["source"]["type"] == "m" and part["mode"] == "import"
    source = ("" if name=="paired" else "powerbi/") + name + ".csv"
    query = "\n".join(part["source"]["expression"])
    assert query.count("File.Contents(") == 1
    assert f'File.Contents(ReportsFolder & "/{source}")' in query, name
    assert (reports/source).is_file() and (reports/source).stat().st_size > 0, source
print("PASS: All nine Power Query bindings and local CSV files checked.")

folder = report/"definition"
prefix = "item/report/definition/"
check(folder/"version.json",prefix+"versionMetadata/1.0.0","2.0.0")
check(folder/"report.json",prefix+"report/2.0.0")
pages = check(folder/"pages/pages.json",prefix+"pagesMetadata/1.0.0")
assert pages["activePageName"] in pages["pageOrder"] and len(set(pages["pageOrder"])) == 3
visuals = set()
for page in pages["pageOrder"]:
    directory = folder/"pages"/page
    meta = check(directory/"page.json",prefix+"page/2.0.0")
    assert meta["name"] == page
    for path in directory.glob("visuals/*/visual.json"):
        item = check(path,prefix+"visualContainer/2.1.0")
        assert item["name"] == path.parent.name and item["name"] not in visuals
        visuals.add(item["name"])
        for role in item["visual"].get("query",{}).get("queryState",{}).values():
            for projection in role["projections"]:
                (kind, field), = projection["field"].items()
                pair = field["Expression"]["SourceRef"]["Entity"],field["Property"]
                assert pair in (measures if kind=="Measure" else columns), pair
assert len(visuals) == 30
assert len(checked) == 39 and set(folder.rglob("*.json")) <= checked
print("PASS: 39 Microsoft schema validations including PBIP. model.bim structurally checked.")
print("3 pages, 30 visuals, 9 tables, 27 measures, 10 relationships. All visual bindings resolved.")
