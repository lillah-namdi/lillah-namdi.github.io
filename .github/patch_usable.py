import io

OLD = 'var usablePrayer = function (value, city) { return !!value && !!value.entries && value.entries.length > 0 && (!city || String(value.calc || "") === cityTune(city)); };'
NEW = 'var usablePrayer = function (value, city) { return !!value && !!value.entries && value.entries.length > 0 && (!city || String(value.calc || "") === cityTune(city) || (city.id === "makkah" && String(value.calc || "") === "")); };'

for path in ["prayer/index.html", "index.html"]:
    s = io.open(path, encoding="utf-8").read()
    assert s.count(OLD) == 1, (path, s.count(OLD))
    s = s.replace(OLD, NEW, 1)
    io.open(path, "w", encoding="utf-8").write(s)
    print("patched", path)
