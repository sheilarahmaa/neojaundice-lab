// Berjalan terpisah agar navigasi, kamera, dan prediksi tetap responsif saat pelatihan.
self.onmessage = async function(event) {
  try {
    const update = text => self.postMessage({type: "progress", text});
    update("Memuat Python dan scikit-learn ke perangkat ini. Pada kunjungan pertama unduhan sekitar 42 MB.");
    const engine = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
    importScripts(new URL("pyodide.js", engine).href);
    const py = await loadPyodide({indexURL: engine});
    await py.loadPackage("scikit-learn");
    const response = await fetch(new URL("model.py", self.location.href));
    if (!response.ok) throw new Error("Gagal memuat fungsi pelatihan.");
    await py.runPythonAsync(await response.text());
    py.globals.set("dataset_json", JSON.stringify(event.data));
    update("Melatih 100 pohon, memeriksa lima lipatan data latih, lalu menguji model pada bayi yang disisihkan…");
    const jsonText = await py.runPythonAsync("import json\njson.dumps(train_model(json.loads(dataset_json)), separators=(',',':'), allow_nan=False)");
    self.postMessage({type: "done", model: JSON.parse(jsonText)});
  } catch (err) {
    self.postMessage({type: "error", text: String(err.message || err).split("\n").pop()});
  }
};
