// LAB.PRINT 0.1.3
/*
 * LAB.PRINT — Illustrator side (ExtendScript, ES3).
 * The panel calls LABPRINT.run(name, jsonArg) and gets a JSON string back.
 * Nothing here ever modifies the user's document: exports run on a temp copy.
 */
var LABPRINT = (function () {
  var MM = 72 / 25.4;
  var seq = 0;

  /* ---- tiny JSON (ExtendScript has none) ---- */
  function q(s) {
    return '"' + String(s).replace(/[\\"\u0000-\u001f\u2028\u2029]/g, function (c) {
      if (c === '\\') return '\\\\';
      if (c === '"') return '\\"';
      if (c === '\n') return '\\n';
      if (c === '\r') return '\\r';
      if (c === '\t') return '\\t';
      var h = c.charCodeAt(0).toString(16);
      while (h.length < 4) h = '0' + h;
      return '\\u' + h;
    }) + '"';
  }
  function str(v) {
    var i, a, k;
    if (v === null || v === undefined) return 'null';
    if (typeof v === 'number') return isFinite(v) ? String(v) : 'null';
    if (typeof v === 'boolean') return v ? 'true' : 'false';
    if (typeof v === 'string') return q(v);
    if (v instanceof Array) {
      a = [];
      for (i = 0; i < v.length; i++) a.push(str(v[i]));
      return '[' + a.join(',') + ']';
    }
    a = [];
    for (k in v) if (v.hasOwnProperty(k)) a.push(q(k) + ':' + str(v[k]));
    return '{' + a.join(',') + '}';
  }
  function r2(n) { return Math.round(n * 100) / 100; }
  function has(arr, v) { for (var i = 0; i < arr.length; i++) if (arr[i] === v) return true; return false; }
  function fname(f) { try { return decodeURI(f.name); } catch (e) { return String(f.name); } }

  /* ---- document info + checks ---- */
  function abInfo(d, i) {
    var ab = d.artboards[i], r = ab.artboardRect; // [left, top, right, bottom], y up
    return { idx: i, name: ab.name, w: r2((r[2] - r[0]) / MM), h: r2((r[1] - r[3]) / MM), rect: [r[0], r[1], r[2], r[3]] };
  }

  function collectFonts(d, limit) {
    var names = [], frames = 0, i, j, tf, w, n, budget = limit || 3000;
    for (i = 0; i < d.textFrames.length && budget > 0; i++) {
      tf = d.textFrames[i]; frames++;
      try {
        n = tf.textRange.characterAttributes.textFont.name;
        if (!has(names, n)) names.push(n);
        w = tf.words;
        for (j = 0; j < w.length && budget > 0; j++, budget--) {
          n = w[j].characterAttributes.textFont.name;
          if (!has(names, n)) names.push(n);
        }
      } catch (e) {}
    }
    return { names: names, frames: d.textFrames.length };
  }

  function getDoc(a) {
    if (app.documents.length === 0) return { none: true };
    var d = app.activeDocument, i, j, it, m, sx, sy, ppi, f, b, r, o;
    var res = {
      name: d.name, saved: d.saved, path: '', dir: '',
      color: d.documentColorSpace === DocumentColorSpace.CMYK ? 'CMYK' : 'RGB',
      artboards: [], checks: {}
    };
    try {
      if (String(d.path) !== '') { res.path = d.fullName.fsName; res.dir = d.path.fsName; }
    } catch (e) {}
    for (i = 0; i < d.artboards.length; i++) res.artboards.push(abInfo(d, i));

    // embedded images
    var rgb = 0, low = 0, minPpi = 0, rasters = d.rasterItems.length;
    for (i = 0; i < rasters && i < 800; i++) {
      it = d.rasterItems[i];
      try {
        if (it.imageColorSpace === ImageColorSpace.RGB) rgb++;
        m = it.matrix;
        sx = Math.sqrt(m.mValueA * m.mValueA + m.mValueB * m.mValueB);
        sy = Math.sqrt(m.mValueC * m.mValueC + m.mValueD * m.mValueD);
        ppi = 72 / Math.max(sx, sy);
        if (ppi < 149.5) { low++; if (!minPpi || ppi < minPpi) minPpi = ppi; }
      } catch (e) {}
    }
    // linked images
    var links = d.placedItems.length, missing = 0;
    for (i = 0; i < links; i++) {
      try { f = d.placedItems[i].file; if (!f || !f.exists) missing++; } catch (e) { missing++; }
    }
    // spot colours
    var spots = [];
    for (i = 0; i < d.spots.length; i++) {
      try {
        if (d.spots[i].colorType === ColorModel.SPOT && d.spots[i].name.charAt(0) !== '[') spots.push(d.spots[i].name);
      } catch (e) {}
    }
    var fonts = collectFonts(d, 3000);

    // how far artwork extends past each artboard edge (mm, negative = stops short)
    var tops = [], L, lay;
    for (L = 0; L < d.layers.length; L++) {
      lay = d.layers[L];
      if (!lay.visible) continue;
      for (j = 0; j < lay.pageItems.length && tops.length < 1500; j++) {
        try { if (!lay.pageItems[j].hidden) tops.push(lay.pageItems[j].visibleBounds); } catch (e) {}
      }
    }
    for (i = 0; i < res.artboards.length; i++) {
      r = res.artboards[i].rect; o = null;
      for (j = 0; j < tops.length; j++) {
        b = tops[j]; // [l, t, r, b]
        if (b[2] < r[0] || b[0] > r[2] || b[1] < r[3] || b[3] > r[1]) continue;
        if (!o) o = [b[0], b[1], b[2], b[3]];
        else { o[0] = Math.min(o[0], b[0]); o[1] = Math.max(o[1], b[1]); o[2] = Math.max(o[2], b[2]); o[3] = Math.min(o[3], b[3]); }
      }
      res.artboards[i].over = o ? [r2((r[0] - o[0]) / MM), r2((o[1] - r[1]) / MM), r2((o[2] - r[2]) / MM), r2((r[3] - o[3]) / MM)] : null;
      delete res.artboards[i].rect;
    }

    res.checks = {
      rasters: rasters, rgbImages: rgb, lowRes: low, minPpi: Math.round(minPpi),
      links: links, missingLinks: missing, spots: spots, fonts: fonts.names, textFrames: fonts.frames
    };

    // small PNG of every artboard for the order sheet
    if (a && a.thumbDir) {
      var dir = new Folder(a.thumbDir), keep = d.artboards.getActiveArtboardIndex(), wasSaved = d.saved, po, pt, sc;
      if (!dir.exists) dir.create();
      res.thumbs = [];
      for (i = 0; i < d.artboards.length; i++) {
        try {
          d.artboards.setActiveArtboardIndex(i);
          pt = Math.max(res.artboards[i].w, res.artboards[i].h) * MM;
          sc = Math.max(1, Math.min(400, (a.thumbPx || 700) / pt * 100));
          po = new ExportOptionsPNG24();
          po.artBoardClipping = true; po.antiAliasing = true; po.transparency = false;
          po.horizontalScale = sc; po.verticalScale = sc;
          f = new File(dir.fsName + '/ab' + i + '.png');
          if (f.exists) f.remove();
          d.exportFile(f, ExportType.PNG24, po);
          res.thumbs.push(f.exists ? f.fsName : '');
        } catch (e) { res.thumbs.push(''); }
      }
      try { d.artboards.setActiveArtboardIndex(keep); } catch (e) {}
      try { if (wasSaved && !d.saved) d.saved = true; } catch (e) {}
    }
    return res;
  }

  /* ---- export ---- */
  function unlockAll(d) {
    function walk(layers) {
      for (var i = 0; i < layers.length; i++) {
        try { layers[i].locked = false; } catch (e) {}
        walk(layers[i].layers);
      }
    }
    walk(d.layers);
    try { app.executeMenuCommand('unlockAll'); } catch (e) {}
    try { d.selection = null; } catch (e) {}
  }

  // Illustrator names multi-artboard output itself (f_Name.ext), so export into an
  // empty temp folder and move whatever came out to the name we want.
  function produce(tmpRoot, ext, target, fn) {
    var dir = new Folder(tmpRoot.fsName + '/o' + (seq++)), i, n, main = null, pick = null, fs, t, got;
    dir.create();
    fn(new File(dir.fsName + '/f.' + ext));
    fs = dir.getFiles();
    var re = ext === 'jpg' ? /\.jpe?g$/ : ext === 'tif' ? /\.tiff?$/ : new RegExp('\\.' + ext + '$');
    for (i = 0; i < fs.length; i++) {
      if (!(fs[i] instanceof File)) continue;
      n = fname(fs[i]).toLowerCase();
      if (!re.test(n)) continue;
      if (/^f\.[a-z]+$/.test(n)) main = fs[i]; else if (!pick) pick = fs[i];
    }
    got = pick || main;
    if (!got) throw new Error('ไม่พบไฟล์ .' + ext + ' ที่ export ออกมา');
    t = new File(target);
    if (t.exists) t.remove();
    if (!got.copy(t)) throw new Error('คัดลอกไฟล์ไม่สำเร็จ: ' + target);
    for (i = 0; i < fs.length; i++) { try { fs[i].remove(); } catch (e) {} }
    try { dir.remove(); } catch (e) {}
  }

  function savePDF(d, file, idx, a, bleedMm) {
    var preset = a.opt.pdfStd === 'PDF/X-1a' ? '[PDF/X-1a:2001]' : a.opt.pdfStd === 'PDF/X-4' ? '[PDF/X-4:2008]' : '[High Quality Print]';
    function opts(usePreset) {
      var o = new PDFSaveOptions(), b = bleedMm * MM;
      if (usePreset) o.pDFPreset = preset;
      o.artboardRange = String(idx + 1);
      o.preserveEditability = false;
      o.viewAfterSaving = false;
      o.bleedLink = true;
      o.bleedOffsetRect = [b, b, b, b];
      o.trimMarks = !!a.marks;
      if (a.marks) o.offset = Math.min(72, Math.max(b, 6));
      return o;
    }
    try { d.saveAs(file, opts(true)); return true; }
    catch (e) { d.saveAs(file, opts(false)); return false; }
  }

  function exportJob(a) {
    if (app.documents.length === 0) return { error: 'ไม่มีไฟล์เปิดอยู่' };
    var src = app.activeDocument;
    if (String(src.path) === '') return { error: 'ไฟล์นี้ยังไม่เคยบันทึก กรุณา Save ก่อน แล้วกด Export อีกครั้ง' };
    if (!src.saved) return { error: 'ไฟล์มีการแก้ไขที่ยังไม่ได้บันทึก กรุณา Save ก่อน แล้วกด Export อีกครั้ง' };

    var srcFile = new File(src.fullName.fsName);
    var start = new Folder(a.start && new Folder(a.start).exists ? a.start : src.path.fsName);
    var parent = a.out ? new Folder(a.out) : start.selectDlg('เลือกที่เก็บ folder งาน (LAB.PRINT)');
    if (!parent) return { cancel: true };
    var out = new Folder(parent.fsName + '/' + a.folder);
    if (!out.exists && !out.create()) return { error: 'สร้าง folder ไม่ได้: ' + out.fsName };

    var warnings = [], files = [], fonts = [], i, j, x, d = null, des, b, o, f, t, n;
    var tmp = new Folder(Folder.temp.fsName + '/labprint_' + (new Date().getTime()));
    tmp.create();
    var ext = fname(srcFile).replace(/^.*\./, '');
    var work = new File(tmp.fsName + '/work.' + ext);
    if (!srcFile.copy(work)) return { error: 'ทำสำเนาไฟล์ไม่สำเร็จ' };

    var level = app.userInteractionLevel;
    app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
    try {
      d = app.open(work);
      unlockAll(d);
      fonts = collectFonts(d, 6000).names;

      // images
      if (a.opt.img === 'link') {
        var linksDir = new Folder(out.fsName + '/Links'), copied = 0;
        for (i = d.placedItems.length - 1; i >= 0; i--) {
          try {
            f = d.placedItems[i].file;
            if (!f || !f.exists) { warnings.push('link หาย 1 รายการ (ข้ามไป)'); continue; }
            if (!linksDir.exists) linksDir.create();
            t = new File(linksDir.fsName + '/' + fname(f));
            if (!t.exists) f.copy(t);
            copied++;
            try { d.placedItems[i].relink(t); } catch (e2) {}
          } catch (e) { warnings.push('คัดลอก link ไม่ได้ 1 รายการ'); }
        }
      } else {
        var emb = 0;
        for (i = d.placedItems.length - 1; i >= 0; i--) {
          try { d.placedItems[i].embed(); } catch (e) { emb++; }
        }
        if (emb) warnings.push('embed รูปไม่ได้ ' + emb + ' รายการ (link หายหรือไฟล์ไม่รองรับ)');
      }

      // fonts
      if (a.opt.font === 'outline') {
        var bad = 0;
        for (i = d.textFrames.length - 1; i >= 0; i--) {
          try { d.textFrames[i].createOutline(); } catch (e) { bad++; }
        }
        if (bad) warnings.push('outline ไม่ได้ ' + bad + ' กล่องข้อความ (อาจอยู่ใน layer ที่ซ่อน)');
      }

      // colour
      if (a.cmyk && d.documentColorSpace !== DocumentColorSpace.CMYK) {
        try { app.executeMenuCommand('doc-color-cmyk'); } catch (e) { warnings.push('แปลงเป็น CMYK ไม่สำเร็จ'); }
        if (d.documentColorSpace !== DocumentColorSpace.CMYK) warnings.push('เอกสารยังเป็น RGB');
      }

      var prevDir = new Folder(out.fsName + '/preview');
      for (x = 0; x < a.designs.length; x++) {
        des = a.designs[x];
        if (des.idx >= d.artboards.length) { warnings.push('ไม่พบ artboard ของ ' + des.base); continue; }
        d.artboards.setActiveArtboardIndex(des.idx);
        var info = abInfo(d, des.idx), longPt = Math.max(info.w, info.h) * MM;

        if (a.fmt.jpg) {
          try {
            if (!prevDir.exists) prevDir.create();
            n = prevDir.fsName + '/' + des.prev + '.jpg';
            produce(tmp, 'jpg', n, function (file) {
              var jo = new ExportOptionsJPEG(), sc = Math.min((a.opt.ppi || 150) / 72 * 100, 4000 / longPt * 100, 776);
              jo.artBoardClipping = true; jo.antiAliasing = true; jo.qualitySetting = 85;
              jo.horizontalScale = sc; jo.verticalScale = sc;
              d.exportFile(file, ExportType.JPEG, jo);
            });
            files.push('preview/' + des.prev + '.jpg');
          } catch (e) { warnings.push(des.base + ' · JPG: ' + e.message); }
        }
        if (a.fmt.tiff) {
          try {
            var ppi = a.opt.ppi || 150, cap = Math.floor(20000 / (longPt / 72));
            if (ppi > cap) { ppi = Math.max(36, cap); warnings.push(des.base + ' · TIFF ลดเหลือ ' + ppi + ' ppi เพราะงานใหญ่มาก'); }
            produce(tmp, 'tif', out.fsName + '/' + des.base + '.tif', function (file) {
              var to = new ExportOptionsTIFF();
              to.resolution = ppi; to.artBoardClipping = true; to.lZWCompression = true;
              to.imageColorSpace = ImageColorSpace.CMYK;
              d.exportFile(file, ExportType.TIFF, to);
            });
            files.push(des.base + '.tif');
          } catch (e) { warnings.push(des.base + ' · TIFF: ' + e.message); }
        }
        if (a.fmt.svg) {
          try {
            produce(tmp, 'svg', out.fsName + '/' + des.base + '.svg', function (file) {
              var so = new ExportOptionsSVG();
              so.saveMultipleArtboards = true; so.artboardRange = String(des.idx + 1);
              so.fontType = SVGFontType.OUTLINEFONT; so.embedRasterImages = true; so.coordinatePrecision = 3;
              d.exportFile(file, ExportType.SVG, so);
            });
            files.push(des.base + '.svg');
          } catch (e) { warnings.push(des.base + ' · SVG: ' + e.message); }
        }
        if (a.fmt.pdf) {
          try {
            var presetOk = true;
            produce(tmp, 'pdf', out.fsName + '/' + des.base + '.pdf', function (file) { presetOk = savePDF(d, file, des.idx, a, des.bleed || 0); });
            if (!presetOk && x === 0) warnings.push('ไม่พบ preset ' + a.opt.pdfStd + ' ในเครื่องนี้ ใช้ค่า PDF มาตรฐานแทน');
            files.push(des.base + '.pdf');
          } catch (e) { warnings.push(des.base + ' · PDF: ' + e.message); }
        }
        if (a.fmt.eps) {
          try {
            produce(tmp, 'eps', out.fsName + '/' + des.base + '.eps', function (file) {
              var eo = new EPSSaveOptions();
              eo.saveMultipleArtboards = true; eo.artboardRange = String(des.idx + 1);
              eo.embedAllFonts = true; eo.embedLinkedFiles = true; eo.cmykPostScript = true;
              d.saveAs(file, eo);
            });
            files.push(des.base + '.eps');
          } catch (e) { warnings.push(des.base + ' · EPS: ' + e.message); }
        }
        if (a.fmt.ai) {
          try {
            produce(tmp, 'ai', out.fsName + '/' + des.base + '.ai', function (file) {
              var io = new IllustratorSaveOptions();
              if (a.opt.aiVer === 'CS6') io.compatibility = Compatibility.ILLUSTRATOR16;
              else if (a.opt.aiVer === 'CC (Legacy)') io.compatibility = Compatibility.ILLUSTRATOR17;
              io.saveMultipleArtboards = true; io.artboardRange = String(des.idx + 1);
              io.embedLinkedFiles = a.opt.img !== 'link'; io.pdfCompatible = true; io.compressed = true; io.embedICCProfile = true;
              d.saveAs(file, io);
            });
            files.push(des.base + '.ai');
          } catch (e) { warnings.push(des.base + ' · AI: ' + e.message); }
        }
      }
    } catch (err) {
      warnings.push('หยุดกลางคัน: ' + (err.message || err) + (err.line ? ' (บรรทัด ' + err.line + ')' : ''));
    } finally {
      try { if (d) d.close(SaveOptions.DONOTSAVECHANGES); } catch (e) {}
      app.userInteractionLevel = level;
      try { app.activeDocument = src; } catch (e) {}
      try {
        var left = tmp.getFiles();
        for (i = 0; i < left.length; i++) { try { left[i].remove(); } catch (e) {} }
        tmp.remove();
      } catch (e) {}
    }
    return { ok: true, out: out.fsName, parent: parent.fsName, files: files, fonts: fonts, warnings: warnings };
  }

  /* ---- file dialogs for the panel (it reads / writes the file itself) ---- */
  var WIN = $.os.indexOf('Windows') >= 0;
  function startDir(p) {
    var f = p ? new Folder(p) : null;
    return f && f.exists ? f : Folder.desktop;
  }
  function pickSave(a) {
    var f = new File(startDir(a.dir).fsName + '/' + a.name), r = null;
    try { r = WIN ? f.saveDlg(a.prompt || 'บันทึกไฟล์', a.filter || '') : f.saveDlg(a.prompt || 'บันทึกไฟล์'); }
    catch (e) { r = f.saveDlg(a.prompt || 'บันทึกไฟล์'); }
    return { path: r ? r.fsName : '' };
  }
  function pickOpen(a) {
    var start = new File(startDir(a.dir).fsName + '/' + (a.name || '')), r = null, ext = a.ext || 'json';
    var filt = WIN ? (a.filter || ('*.' + ext)) : function (x) { return x instanceof Folder || new RegExp('\\.' + ext + '$', 'i').test(x.name); };
    try { r = start.openDlg(a.prompt || 'เลือกไฟล์', filt, false); }
    catch (e) { r = start.openDlg(a.prompt || 'เลือกไฟล์'); }
    return { path: r ? r.fsName : '' };
  }

  function openFolder(a) {
    var f = new Folder(a.path);
    return { ok: f.exists && f.execute() };
  }

  var API = { getDoc: getDoc, exportJob: exportJob, openFolder: openFolder, pickSave: pickSave, pickOpen: pickOpen, ping: function () { return { ok: true, app: app.version }; } };

  return {
    run: function (name, arg) {
      try {
        var a = arg ? eval('(' + arg + ')') : null;
        if (!API[name]) return str({ error: 'unknown call ' + name });
        return str(API[name](a));
      } catch (e) {
        return str({ error: String(e.message || e) + (e.line ? ' (host.jsx บรรทัด ' + e.line + ')' : '') });
      }
    }
  };
})();
