// Fungsi murni. Angka sRGB, acuan putih, median, dan pembulatan mengikuti ekstraktor Python.
(function (root) {
  "use strict";
  const linear = Float64Array.from({ length: 256 }, (_, i) => {
    const v = i / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  const delta = 6 / 29;
  function labRoot(t) { return t > delta ** 3 ? Math.cbrt(t) : t / (3 * delta ** 2) + 4 / 29; }
  function median(array) {
    array.sort();
    const half = Math.floor(array.length / 2);
    return array.length % 2 ? array[half] : (array[half - 1] + array[half]) / 2;
  }
  function roi(width, height, cx = 0.5, cy = 0.5) {
    const side = Math.max(1, Math.floor(Math.min(width, height) / 5));
    const fit = (extent, center) => Math.min(extent - side, Math.max(0, Math.floor(extent * center - side / 2)));
    return {x: fit(width, cx), y: fit(height, cy), side};
  }
  function extract(rgba) {
    const n = rgba.length / 4;
    const channels = [new Float64Array(n), new Float64Array(n), new Float64Array(n)];
    let count = 0, clipped = 0;
    for (let i = 0; i < rgba.length; i += 4) {
      if (rgba[i + 3] < 250) continue;
      const r = linear[rgba[i]], g = linear[rgba[i + 1]], b = linear[rgba[i + 2]];
      const x = labRoot((0.4124564*r + 0.3575761*g + 0.1804375*b)/0.95047);
      const y = labRoot(0.2126729*r + 0.7151522*g + 0.0721750*b);
      const z = labRoot((0.0193339*r + 0.1191920*g + 0.9503041*b)/1.08883);
      channels[0][count] = 116*y - 16;
      channels[1][count] = 500*(x-y);
      channels[2][count] = 200*(y-z);
      if (y < labRoot(0.002) || y > labRoot(0.95)) clipped++;
      count++;
    }
    if (count < n*0.8 || !count) throw new Error("Sebagian besar bingkai transparan. Geser ke area kulit yang utuh.");
    if (clipped/count > 0.90) throw new Error("Bingkai terlalu gelap atau terlalu terang. Pilih bagian kulit lain atau ambil ulang foto.");
    return channels.map(ch => Number(median(ch.subarray(0,count)).toFixed(4)));
  }
  function score(model, features) {
    const x = features.map(Math.fround);
    let total = 0;
    for (const nodes of model.trees) {
      let node = nodes[0];
      while (Array.isArray(node)) {
        const [f, cut, left, right] = node;
        node = nodes[x[f] <= cut ? left : right];
      }
      total += node;
    }
    return total / model.trees.length;
  }
  root.NeoLab = {roi, extract, score};
  if (typeof module !== "undefined" && module.exports) module.exports = root.NeoLab;
})(globalThis);
