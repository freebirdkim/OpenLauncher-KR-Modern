// FA / VO Helper (OpenLauncher section in E-Sys): edit a vehicle order (FA) with option, HO-word and E-word lists, checked
// as you go against Open CAFD Map's shipped tables (data\fa\) and E-Sys's own PsdZ:
//   - the type key exists (tables; PsdZ for your psdzdata);
//   - each option is offered for the type key and the build date (ISTA-based lists, or KIS class lists and windows);
//   - no two options from the same class (one transmission, one HiFi, ...);
//   - Check CAFDs: the target SVT PsdZ calculates for the FA, and which of its CAFDs your psdzdata doesn't have.
// Apply hands the edited FA to E-Sys's FA editor (E-Sys marks it changed); saving it and writing it to the car stay in
// E-Sys, as always. Nothing here writes to the car. Loaded by tools.js.
(function (h) {
  var tr = h.tr;
  function tf(template, pairs) {   // fill {name} placeholders (same template string for every language)
    var s = template;
    for (var i = 0; i < pairs.length; i += 2) s = s.split("{" + pairs[i] + "}").join(String(pairs[i + 1]));
    return s;
  }
  var System = java.lang.System, File = java.io.File, Sw = javax.swing, Awt = java.awt;
  var log = h.log, cls = h.cls;
  var DATA = new File(h.dataDir, "fa");
  var FA_DIR = h.esysDataDir ? new File(h.esysDataDir, "FA") : null;
  var RED = new Awt.Color(0xB4, 0x23, 0x18), ORANGE = new Awt.Color(0xB5, 0x5A, 0x00), GREEN = new Awt.Color(0x0B, 0x7A, 0x3E),
      GREY = new Awt.Color(0x80, 0x80, 0x88), BLUE = new Awt.Color(0x2A, 0x5D, 0xA8);
  var FLAG = { S: "standard", O: "optional", T: "with type key", C: "allowed (class)", V: "available" };
  var FLAG_KO = { S: "\uD45C\uC900", O: "\uC120\uD0DD \uC0AC\uC591", T: "\uD0C0\uC785 \uD0A4 \uD3EC\uD568", C: "\uD5C8\uC6A9(\uD074\uB798\uC2A4)", V: "\uC0AC\uC6A9 \uAC00\uB2A5" };
  function flagText(f) { return tr(FLAG[f], null, FLAG_KO[f] || FLAG[f]); }

  // ------------------------------------------------------------------ shipped tables
  function gzReader(name) {
    return new java.io.BufferedReader(new java.io.InputStreamReader(
      new java.util.zip.GZIPInputStream(new java.io.FileInputStream(new File(DATA, name)), 65536), "UTF-8"), 65536);
  }
  var D = null;
  function tables() {
    if (D) return D;
    var d = { types: {}, codes: {}, series: {}, lists: {} }, r, line;
    r = gzReader("typekeys.tsv.gz"); r.readLine();
    while ((line = r.readLine()) !== null) {
      var f = String(line).split("\t");
      d.types[f[0]] = { tk: f[0], main: f[1] ? f[1].split(",") : [], series: f[2], model: f[3], body: f[4], market: f[5],
                        drive: f[6], engine: f[7], group: f[8], list: f[9], sources: f[10] || "" };
    }
    r.close();
    r = gzReader("codes.tsv.gz"); r.readLine();
    while ((line = r.readLine()) !== null) {
      var c = String(line).split("\t");
      d.codes[c[0]] = { kind: c[1], title: c[2] || "", classes: (c[3] ? c[3].split(",") : []).map(function (x) {
        var p = x.split(":"); return { group: p[0], cls: p[1], strict: p[2] !== "soft" };
      }) };
    }
    r.close();
    r = gzReader("series.tsv.gz"); r.readLine();
    while ((line = r.readLine()) !== null) {
      var s = String(line).split("\t");
      (d.series[s[0]] = d.series[s[0]] || {})[s[1]] = s[2] ? s[2].split(" ") : [];
    }
    r.close();
    D = d;
    log("FA Helper: tables loaded (" + Object.keys(d.types).length + " type keys, " + Object.keys(d.codes).length + " codes)");
    return d;
  }
  // option list of a type key: code -> [{flag, from, to}] (lists are stored in id order: stop after the id)
  function optionList(id) {
    var d = tables();
    if (!id) return null;
    if (d.lists[id]) return d.lists[id];
    var out = {}, want = parseInt(id, 10), r = gzReader("options.tsv.gz"), line;
    r.readLine();
    while ((line = r.readLine()) !== null) {
      var s = String(line), tab = s.indexOf("\t"), n = parseInt(s.substring(0, tab), 10);
      if (n < want) continue;
      if (n > want) break;
      var f = s.split("\t");
      (out[f[1]] = out[f[1]] || []).push({ flag: f[2], from: f[3], to: f[4] });
    }
    r.close();
    return (d.lists[id] = out);
  }
  function describe(t) {
    if (!t) return "";
    return [t.series, t.model, t.body, t.market, t.drive, t.engine].filter(function (x) { return x; }).join(" \u00B7 ");
  }
  function ymOf(tc) {          // FA timeCriteria MMYY -> YYYYMM
    var m = /^(\d\d)(\d\d)$/.exec(String(tc || ""));
    return m ? (parseInt(m[2], 10) < 80 ? "20" : "19") + m[2] + m[1] : "";
  }
  function fmtYm(s) { return s ? s.substring(4, 6) + "/" + s.substring(0, 4) : "\u2026"; }
  function inWindow(row, ym) { return !ym || ((!row.from || row.from <= ym) && (!row.to || ym <= row.to)); }

  // ------------------------------------------------------------------ checks (tables only; fast, run on every change)
  // st = { series, tk, ym, sa:{}, ho:{}, e:{} } -> { items: [{level, text}], code: {CODE: {level, note}} }
  function check(st) {
    var d = tables(), items = [], per = {};
    function mark(code, level, note) {
      var cur = per[code];
      var rank = { bad: 3, warn: 2, info: 1 };
      if (!cur || rank[level] > rank[cur.level]) per[code] = { level: level, note: note };
    }
    var t = d.types[st.tk];
    if (!st.tk) items.push({ level: "warn", text: tr("No type key in the FA.", null, "FA\uC5D0 \uD0C0\uC785 \uD0A4\uAC00 \uC5C6\uC2B5\uB2C8\uB2E4.") });
    else if (!t) items.push({ level: "bad", text: tf(tr("Type key {tk} isn't in Open CAFD Map's tables (not a known BMW type key, or newer than the tables: Check for updates).", null, "{tk} \uD0C0\uC785 \uD0A4\uAC00 Open CAFD Map \uD45C\uC5D0 \uC5C6\uC2B5\uB2C8\uB2E4(\uC54C\uB824\uC9C4 BMW \uD0C0\uC785 \uD0A4\uAC00 \uC544\uB2C8\uAC70\uB098 \uD45C\uBCF4\uB2E4 \uC0C8\uB85C\uC6B4 \uD0A4\uC785\uB2C8\uB2E4: \uC5C5\uB370\uC774\uD2B8 \uD655\uC778)."), ["tk", st.tk]) });
    else {
      items.push({ level: "ok", text: tf(tr("Type key {tk}: {desc}", null, "\uD0C0\uC785 \uD0A4 {tk}: {desc}"), ["tk", st.tk, "desc", describe(t)])
        + (t.main.length ? tf(tr("  (main series {list})", null, "  (\uBA54\uC778 \uC2DC\uB9AC\uC988 {list})"), ["list", t.main.join(", ")]) : "") });
      if (st.series && t.main.length && t.main.indexOf(st.series) < 0)
        items.push({ level: "warn", text: tf(tr("The FA says main series {series}, but type key {tk} belongs to {list}.", null, "FA\uC5D0\uB294 \uBA54\uC778 \uC2DC\uB9AC\uC988\uAC00 {series}\uB85C \uB418\uC5B4 \uC788\uC9C0\uB9CC {tk} \uD0C0\uC785 \uD0A4\uB294 {list}\uC5D0 \uC18D\uD569\uB2C8\uB2E4."), ["series", st.series, "tk", st.tk, "list", t.main.join(", ")]) });
    }
    if (!st.ym) items.push({ level: "warn", text: tr("No build date (time criteria, MMYY) in the FA.", null, "FA\uC5D0 \uC0DD\uC0B0 \uB0A0\uC9DC(\uC2DC\uAC04 \uAE30\uC900, MMYY)\uAC00 \uC5C6\uC2B5\uB2C8\uB2E4.") });

    var opts = t ? optionList(t.list) : null, ista = t && t.sources.indexOf("I") >= 0;
    // build date against the type key's production run (its standard options' windows)
    if (opts && ista && st.ym) {
      var first = "", last = "";
      Object.keys(opts).forEach(function (o) {
        opts[o].forEach(function (r) {
          if (r.flag !== "S") return;
          if (r.from && (!first || r.from < first)) first = r.from;
          if (r.to && (!last || r.to > last)) last = r.to;
        });
      });
      if ((first && st.ym < first) || (last && st.ym > last))
        items.push({ level: "warn", text: tf(tr("Build date {ym} is outside {tk}'s production ({from}\u2013{to}).", null, "\uC0DD\uC0B0 \uB0A0\uC9DC {ym}\uC774(\uAC00) {tk}\uC758 \uC0DD\uC0B0 \uAE30\uAC04({from}\u2013{to}) \uBC16\uC785\uB2C8\uB2E4."), ["ym", fmtYm(st.ym), "tk", st.tk, "from", fmtYm(first), "to", fmtYm(last)]) });
    }
    var selected = Object.keys(st.sa);
    // validity per option
    selected.forEach(function (code) {
      var c = d.codes[code], rows = opts ? opts[code] : null;
      var knownSeries = st.series && d.series[st.series] && (d.series[st.series].SA || []).indexOf(code) >= 0;
      if (!c && !knownSeries && !rows) { mark(code, "bad", tr("unknown option code", null, "\uC54C \uC218 \uC5C6\uB294 \uC635\uC158 \uCF54\uB4DC")); return; }
      if (opts && ista) {
        if (!rows) { mark(code, "bad", tf(tr("not offered for {tk}", null, "{tk}\uC5D0 \uC5C6\uB294 \uC635\uC158"), ["tk", st.tk])); return; }
        if (st.ym && !rows.some(function (r) { return inWindow(r, st.ym); })) {
          mark(code, "warn", tf(tr("not available in {ym} ({list})", null, "{ym}\uC5D0 \uC0AC\uC6A9\uD560 \uC218 \uC5C6\uC74C ({list})"), ["ym", fmtYm(st.ym), "list", rows.map(function (r) { return fmtYm(r.from) + "\u2013" + fmtYm(r.to); }).join(", ")]));
        }
      } else if (opts) {
        // KIS lists: class lists say which options of a class the type key allows; windows say when
        var group = t.group;
        (c ? c.classes : []).forEach(function (k) {
          if (k.group !== group) return;
          var allowed = Object.keys(opts).filter(function (o) {
            return (opts[o] || []).some(function (r) { return r.flag === "C"; }) &&
                   d.codes[o] && d.codes[o].classes.some(function (x) { return x.group === group && x.cls === k.cls; });
          });
          if (allowed.length && allowed.indexOf(code) < 0) mark(code, "bad", tf(tr("not allowed for {tk} ({cls}: {list})", null, "{tk}\uC5D0 \uD5C8\uC6A9\uB418\uC9C0 \uC54A\uC74C ({cls}: {list})"), ["tk", st.tk, "cls", k.cls, "list", allowed.join(", ")]));
        });
        var win = (rows || []).filter(function (r) { return r.flag === "V"; });
        if (st.ym && win.length && !win.some(function (r) { return inWindow(r, st.ym); }))
          mark(code, "warn", tf(tr("not available in {ym}", null, "{ym}\uC5D0 \uC0AC\uC6A9\uD560 \uC218 \uC5C6\uC74C"), ["ym", fmtYm(st.ym)]));
      }
    });
    // conflicts: two options from one class (of this type key's KIS group)
    var byClass = {};
    selected.forEach(function (code) {
      var c = d.codes[code];
      (c ? c.classes : []).forEach(function (k) {
        if (t && t.group && k.group !== t.group) return;
        var key = k.cls;
        (byClass[key] = byClass[key] || { strict: k.strict, codes: [] });
        if (byClass[key].codes.indexOf(code) < 0) byClass[key].codes.push(code);
        byClass[key].strict = byClass[key].strict && k.strict;
      });
    });
    Object.keys(byClass).forEach(function (k) {
      var b = byClass[k];
      if (b.codes.length < 2) return;
      var names = b.codes.map(function (x) { return x + (d.codes[x] && d.codes[x].title ? " (" + d.codes[x].title + ")" : ""); });
      items.push({ level: b.strict ? "bad" : "warn", text: tf(tr("Conflict: only one {cls} option at a time, but the FA has {names}.", null, "\uCDA9\uB3CC: {cls} \uC635\uC158\uC740 \uD55C \uBC88\uC5D0 \uD558\uB098\uB9CC \uAC00\uB2A5\uD558\uC9C0\uB9CC FA\uC5D0 {names}\uC774(\uAC00) \uC788\uC2B5\uB2C8\uB2E4."), ["cls", k, "names", names.join(tr(" and ", null, ", "))]) });
      b.codes.forEach(function (x) { mark(x, b.strict ? "bad" : "warn", tf(tr("conflicts with {list}", null, "{list}\uACFC(\uC640) \uCDA9\uB3CC"), ["list", b.codes.filter(function (y) { return y !== x; }).join(", ")])); });
    });
    // standard options of this type key missing from the FA
    if (opts && ista) {
      var missing = Object.keys(opts).filter(function (o) {
        return !st.sa[o] && opts[o].some(function (r) { return r.flag === "S" && inWindow(r, st.ym); });
      });
      if (missing.length) items.push({ level: "info", text: tf(tr("Standard for {tk} but not in the FA: {list}.", null, "{tk}\uC758 \uD45C\uC900\uC774\uC9C0\uB9CC FA\uC5D0 \uC5C6\uC74C: {list}."), ["tk", st.tk, "list", missing.join(" ")]) });
    } else if (t && !ista) {
      items.push({ level: "info", text: tf(tr("Only KIS class lists for {tk}: options outside those classes can't be checked against the type key.", null, "{tk}\uC5D0\uB294 KIS \uD074\uB798\uC2A4 \uBAA9\uB85D\uB9CC \uC788\uC2B5\uB2C8\uB2E4: \uADF8 \uD074\uB798\uC2A4 \uBC16\uC758 \uC635\uC158\uC740 \uD0C0\uC785 \uD0A4\uC640 \uB300\uC870\uD560 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4."), ["tk", st.tk]) });
    }
    // HO / E words this main series doesn't know
    ["ho", "e"].forEach(function (kind) {
      var list = st.series && d.series[st.series] ? d.series[st.series][kind === "ho" ? "HO" : "E"] || [] : [];
      Object.keys(st[kind]).forEach(function (w) {
        if (list.length && list.indexOf(w) < 0 && !d.codes[w]) mark(w, "warn", tf(tr("not a known {kind}-word for {series}", null, "{series}\uC758 \uC54C\uB824\uC9C4 {kind} \uC6CC\uB4DC\uAC00 \uC544\uB2D8"), ["kind", kind === "ho" ? "HO" : "E", "series", st.series]));
      });
    });
    var bad = Object.keys(per).filter(function (k) { return per[k].level === "bad"; }).length;
    var warn = Object.keys(per).filter(function (k) { return per[k].level === "warn"; }).length;
    if (bad || warn) items.splice(1, 0, { level: bad ? "bad" : "warn", text: tf(tr("{bad} problem(s), {warn} warning(s) in the codes (marked in the lists).", null, "\uCF54\uB4DC\uC5D0 \uBB38\uC81C {bad}\uAC1C, \uACBD\uACE0 {warn}\uAC1C (\uBAA9\uB85D\uC5D0 \uD45C\uC2DC\uB428)."), ["bad", bad, "warn", warn]) });
    else if (t) items.splice(1, 0, { level: "ok", text: tf(tr("All codes fit {tk}", null, "\uBAA8\uB4E0 \uCF54\uB4DC\uAC00 {tk}\uC5D0 \uB9DE\uC2B5\uB2C8\uB2E4"), ["tk", st.tk]) + (st.ym ? tf(tr(" in {ym}", null, " ({ym} \uAE30\uC900)"), ["ym", fmtYm(st.ym)]) : "") + "." });
    return { items: items, code: per };
  }

  // ------------------------------------------------------------------ E-Sys: the FA it has open, PsdZ
  function getField(obj, clazz, name) {
    var c = clazz;
    while (c) {
      try { var f = c.getDeclaredField(name); f.setAccessible(true); return f.get(obj); } catch (e) { c = c.getSuperclass(); }
    }
    return null;
  }
  var FalLogic = cls("com.bmw.esys.domain.fa.FalLogic");
  var fileHandling = new java.util.IdentityHashMap();   // FalLogic -> its editor's DefaultFileHandlingController
  var moduleOf = new java.util.IdentityHashMap();       // FalLogic -> E-Sys module it belongs to (Coding, FA editor, ...)
  function moduleName(lg) {
    var m = String(moduleOf.get(lg) || "");
    return /coding/i.test(m) ? tr("Coding", null, "\uCF54\uB529") : /fa|fal/i.test(m) ? tr("FA editor", null, "FA \uD3B8\uC9D1\uAE30") : (m || "E-Sys");
  }
  // every FalLogic E-Sys's modules hold (Coding's vehicle order, the FA editor), with a document loaded first
  function faLogics() {
    var out = [], seen = new java.util.IdentityHashMap(), Tree = cls("com.bmw.esys.gui.AbstractTreeController");
    var inst = getField(null, cls("com.bmw.esys.gui.control.EsysController"), "instance");
    var mods = inst ? getField(inst, cls("com.bmw.esys.gui.control.EsysController"), "cacheModules") : null;
    if (!mods || !FalLogic || !Tree) return out;
    var queue = [], it = mods.entrySet().iterator();
    while (it.hasNext()) { var me = it.next(); queue.push({ o: me.getValue(), d: 0, mod: String(me.getKey()) }); }
    while (queue.length) {
      var e = queue.shift(), o = e.o;
      if (!o || seen.containsKey(o)) continue;
      seen.put(o, true);
      if (Tree.isInstance(o)) {
        var lg = null;
        try { lg = o.getLogic(); } catch (eL) {}
        if (lg && FalLogic.isInstance(lg) && out.indexOf(lg) < 0) {
          out.push(lg);
          var fh = getField(o, Tree, "fileHandling");      // E-Sys's file handling for that editor (shows the model)
          if (fh) fileHandling.put(lg, fh);
          moduleOf.put(lg, e.mod);
        }
      }
      if (e.d >= 3) continue;
      var c = o.getClass();
      while (c && String(c.getName()).indexOf("com.bmw.esys.gui") === 0) {
        var fs = c.getDeclaredFields();
        for (var i = 0; i < fs.length; i++) {
          if (fs[i].getType().isPrimitive() || java.lang.reflect.Modifier.isStatic(fs[i].getModifiers())) continue;
          try { fs[i].setAccessible(true); var v = fs[i].get(o); if (v && String(v.getClass().getName()).indexOf("com.bmw.esys.gui") === 0) queue.push({ o: v, d: e.d + 1, mod: e.mod }); } catch (eF) {}
        }
        c = c.getSuperclass();
      }
    }
    out.sort(function (a, b) { return (b.getModel() ? 1 : 0) - (a.getModel() ? 1 : 0); });
    return out;
  }
  function activeId(logic) {
    try { var id = logic.getActivatedFa(); if (id) return id; } catch (e) {}
    try { var m = logic.getModel(); return m && m.getId().size() ? m.getId().get(0) : null; } catch (e2) { return null; }
  }
  function stateOf(id) {
    var sfa = id && id.getFa() ? id.getFa().getStandardFA() : null;
    var st = { series: "", tk: "", ym: "", tc: "", sa: {}, ho: {}, e: {} };
    if (!sfa) return st;
    st.series = String(sfa.getSeries() || ""); st.tk = String(sfa.getTypeKey() || ""); st.tc = String(sfa.getTimeCriteria() || "");
    st.ym = ymOf(st.tc);
    function put(list, into) { if (list) for (var i = 0; i < list.size(); i++) into[String(list.get(i)).trim()] = true; }
    if (sfa.getSaCodes()) put(sfa.getSaCodes().getSaCode(), st.sa);
    if (sfa.getHoCodes()) put(sfa.getHoCodes().getHoCode(), st.ho);
    if (sfa.getECodes()) put(sfa.getECodes().getECode(), st.e);
    return st;
  }
  // copy of an FA (TFaList) through JAXB, so E-Sys's own document is only replaced on Apply
  var TFaList = cls("com.bmw.esys.domain.jaxb.fal.TFaList");
  // The JAXB API that matches a model class: javax.xml.bind up to E-Sys 25.x, jakarta.xml.bind from E-Sys 26.04 on
  // (its domain classes carry jakarta annotations; the wrong API reads and writes them empty).
  function jaxbFor(cls) {
    var anns = cls.getAnnotations();
    for (var i = 0; i < anns.length; i++) {
      if (String(anns[i].annotationType().getName()).indexOf("jakarta.") === 0) return Packages.jakarta.xml.bind;
    }
    return Packages.javax.xml.bind;
  }
  function JB() { return jaxbFor(TFaList); }
  // <faList> element around an FA list. Not `new JB().JAXBElement(...)`: that runs `new JB()` and then calls the class
  // as a function (TypeError "JAXBElement is not a function")
  function faListElement(list) {
    var JAXBElement = JB().JAXBElement;
    return new JAXBElement(new javax.xml.namespace.QName("", "faList"), TFaList, list);
  }
  function copyList(list) {
    var ctx = JB().JAXBContext.newInstance(Java.to([TFaList], "java.lang.Class[]"));
    var bos = new java.io.ByteArrayOutputStream();
    ctx.createMarshaller().marshal(faListElement(list), bos);
    return ctx.createUnmarshaller().unmarshal(new javax.xml.transform.stream.StreamSource(new java.io.ByteArrayInputStream(bos.toByteArray())), TFaList).getValue();
  }
  // write st into an FA id (in place)
  function applyState(id, st) {
    var sfa = id.getFa().getStandardFA();
    sfa.setTypeKey(st.tk);
    if (st.tc) sfa.setTimeCriteria(st.tc);
    function setList(getter, holderCls, setHolder, listGetter, codes) {
      var holder = getter();
      if (!holder) { holder = new (Java.type(holderCls))(); setHolder(holder); }
      var l = listGetter(holder);
      l.clear();
      Object.keys(codes).sort().forEach(function (c) { l.add(c); });
    }
    setList(function () { return sfa.getSaCodes(); }, "com.bmw.esys.domain.jaxb.fal.TStandardFA$SaCodes",
            function (x) { sfa.setSaCodes(x); }, function (x) { return x.getSaCode(); }, st.sa);
    setList(function () { return sfa.getHoCodes(); }, "com.bmw.esys.domain.jaxb.fal.TStandardFA$HoCodes",
            function (x) { sfa.setHoCodes(x); }, function (x) { return x.getHoCode(); }, st.ho);
    setList(function () { return sfa.getECodes(); }, "com.bmw.esys.domain.jaxb.fal.TStandardFA$ECodes",
            function (x) { sfa.setECodes(x); }, function (x) { return x.getECode(); }, st.e);
  }

  var cafdIndex = null;   // psdzdata CAFDs: id -> [versions]
  function cafds() {
    if (cafdIndex) return cafdIndex;
    var idx = {}, root = Java.type("com.bmw.esys.domain.psdz.PsdzConfiguration").getInstance().getRoot();
    var names = new File(root, "psdzdata\\swe\\cafd").list() || [];
    for (var i = 0; i < names.length; i++) {
      var m = /^cafd_([0-9a-f]{8})\.caf\.(\d{3})_(\d{3})_(\d{3})/i.exec(String(names[i]));
      if (m) (idx[m[1].toLowerCase()] = idx[m[1].toLowerCase()] || []).push(m[2] + "_" + m[3] + "_" + m[4]);
    }
    return (cafdIndex = idx);
  }
  function pad3(v) { var s = String(v); while (s.length < 3) s = "0" + s; return s; }
  // target SVT for an FA id at an I-step: ECU:cafd -> {ecu, id, ver}
  function targetCafds(id, iStep) {
    var pl = Java.type("com.bmw.esys.domain.psdz.PsdzLogic").getInstance(), out = {};
    var svt = pl.generateSvtTarget(id, iStep);
    Java.from(svt.getStandardSVT().getEcu()).forEach(function (e) {
      var svk = e.getStandardSVK();
      (svk ? Java.from(svk.getPartIdentification()) : []).forEach(function (p) {
        if (!/CAFD/i.test(String(p.getProcessClass()))) return;
        var cid = String(p.getId()).toLowerCase();
        out[e.getBaseVariant() + ":" + cid] = { ecu: String(e.getBaseVariant()), id: cid,
          ver: pad3(p.getMainVersion()) + "_" + pad3(p.getSubVersion()) + "_" + pad3(p.getPatchVersion()) };
      });
    });
    return out;
  }
  function possibleISteps(id) {
    var pl = Java.type("com.bmw.esys.domain.psdz.PsdzLogic").getInstance();
    var psdzFa = Java.type("com.bmw.esys.domain.fa.FalLogic").getModelAsPsdz(id);   // static: needs the type, not the Class
    return Java.from(pl.getPossibleIStufe(psdzFa)).map(String);
  }

  // ------------------------------------------------------------------ the view
  function build() {
    var root = new Sw.JPanel(new Awt.BorderLayout(0, 6));
    root.setBorder(Sw.BorderFactory.createEmptyBorder(4, 4, 4, 4));
    var GBC = Awt.GridBagConstraints;
    function gbc(x, y, wx, fill, w) {
      var c = new GBC(); c.gridx = x; c.gridy = y; c.weightx = wx; c.fill = fill || GBC.NONE; c.gridwidth = w || 1;
      c.insets = new Awt.Insets(2, 4, 2, 4); c.anchor = GBC.WEST; return c;
    }
    var S = { logic: null, list: null, id: null, base: null, st: null, result: null, onlyThis: true, iSteps: [] };

    // --- top: source, type key, build date, I-step
    var top = new Sw.JPanel(new Awt.GridBagLayout());
    top.setBorder(Sw.BorderFactory.createTitledBorder(tr("FA / VO Helper (Open CAFD Map)", "FA / VO \u52A9\u624B\uFF08Open CAFD Map\uFF09", "FA / VO \uB3C4\uC6B0\uBBF8 (Open CAFD Map)")));
    var src = new Sw.JLabel(tr("No FA yet: read E-Sys's FA (Coding > Vehicle order) or open an FA file.", "\u8FD8\u6CA1\u6709 FA\uFF1A\u8BFB\u53D6 E-Sys \u4E2D\u7684 FA\uFF08\u8BBE\u7801 > \u8F66\u8F86\u8BA2\u5355\uFF09\uFF0C\u6216\u6253\u5F00 FA \u6587\u4EF6\u3002", "\uC544\uC9C1 FA\uAC00 \uC5C6\uC2B5\uB2C8\uB2E4: E-Sys\uC758 FA\uB97C \uC77D\uAC70\uB098(Coding > Vehicle order) FA \uD30C\uC77C\uC744 \uC5EC\uC138\uC694."));
    var bRead = new Sw.JButton(tr("Read from E-Sys", "\u4ECE E-Sys \u8BFB\u53D6", "E-Sys\uC5D0\uC11C \uC77D\uAE30")), bOpen = new Sw.JButton(tr("Open FA file...", "\u6253\u5F00 FA \u6587\u4EF6...", "FA \uD30C\uC77C \uC5F4\uAE30..."));
    var tkBox = new Sw.JComboBox(); tkBox.setEditable(true); tkBox.setPrototypeDisplayValue("8888  G20 \u00B7 330i xDrive \u00B7 SEDAN \u00B7 USA \u00B7 AWD \u00B7 B46 \u00B7\u00B7\u00B7\u00B7\u00B7");
    var tkInfo = new Sw.JLabel(" ");
    var dateField = new Sw.JTextField(5); dateField.setToolTipText(tr("Build date as in the FA: MMYY, e.g. 0722 = July 2022", null, "FA\uC5D0 \uC801\uD78C \uC0DD\uC0B0 \uB0A0\uC9DC: MMYY, \uC608: 0722 = 2022\uB144 7\uC6D4"));
    var iStepBox = new Sw.JComboBox(); iStepBox.setPrototypeDisplayValue("S18A-26-07-560 \u00B7\u00B7\u00B7\u00B7");
    var only = new Sw.JCheckBox(tr("Only this type key's options", "\u4EC5\u6B64\u578B\u53F7\u4EE3\u7801\u7684\u914D\u7F6E", "\uC774 \uD0C0\uC785 \uD0A4\uC758 \uC635\uC158\uB9CC"), true);
    top.add(src, gbc(0, 0, 1, GBC.HORIZONTAL, 4)); top.add(bRead, gbc(4, 0, 0)); top.add(bOpen, gbc(5, 0, 0));
    top.add(new Sw.JLabel(tr("Type key", "\u578B\u53F7\u4EE3\u7801", "\uD0C0\uC785 \uD0A4")), gbc(0, 1, 0)); top.add(tkBox, gbc(1, 1, 0.5, GBC.HORIZONTAL));
    top.add(new Sw.JLabel(tr("Build date (MMYY)", "\u751F\u4EA7\u65E5\u671F\uFF08\u6708\u5E74\uFF09", "\uC0DD\uC0B0 \uB0A0\uC9DC (MMYY)")), gbc(2, 1, 0)); top.add(dateField, gbc(3, 1, 0));
    top.add(new Sw.JLabel(tr("I-step", "I \u7EA7", "I-step")), gbc(4, 1, 0)); top.add(iStepBox, gbc(5, 1, 0));
    top.add(tkInfo, gbc(0, 2, 1, GBC.HORIZONTAL, 4)); top.add(only, gbc(4, 2, 0, GBC.NONE, 2));
    root.add(top, Awt.BorderLayout.NORTH);

    // --- three lists: options (SALAPA), HO-words, E-words
    var COLS = ["", "Code", "Description", "Note"];
    var COLS_KO = ["", "\uCF54\uB4DC", "\uC124\uBA85", "\uBA54\uBAA8"];
    function column(kind, title) {
      var rows = [], search = new Sw.JTextField();
      var label = new Sw.JLabel(title);
      var model = new Sw.table.AbstractTableModel({
        getRowCount: function () { return rows.length; },
        getColumnCount: function () { return 4; },
        getColumnName: function (c) { return tr(COLS[c], null, COLS_KO[c]); },
        getColumnClass: function (c) { return c === 0 ? java.lang.Boolean.class : java.lang.String.class; },
        isCellEditable: function (r, c) { return c === 0 && !!S.st; },
        getValueAt: function (r, c) {
          var x = rows[r];
          if (c === 0) return java.lang.Boolean.valueOf(!!S.st[kind][x.code]);
          if (c === 1) return x.code;
          if (c === 2) return x.title;
          var p = S.result ? S.result.code[x.code] : null;
          return p && S.st[kind][x.code] ? p.note : x.note;
        },
        setValueAt: function (v, r, c) {
          var code = rows[r].code;
          if (v) S.st[kind][code] = true; else delete S.st[kind][code];
          changed();
        }
      });
      var base = new Sw.table.DefaultTableCellRenderer();
      var renderer = new Sw.table.TableCellRenderer({
        getTableCellRendererComponent: function (t, v, sel, foc, row, col) {
          var comp = base.getTableCellRendererComponent(t, v, sel, foc, row, col), x = rows[row];
          var p = S.result && x && S.st[kind][x.code] ? S.result.code[x.code] : null;
          if (!sel) comp.setForeground(p ? (p.level === "bad" ? RED : p.level === "warn" ? ORANGE : t.getForeground())
                                         : x && x.dim ? GREY : t.getForeground());
          comp.setFont(t.getFont().deriveFont(x && S.st && S.st[kind][x.code] ? Awt.Font.BOLD : Awt.Font.PLAIN));
          comp.setToolTipText(p ? p.note : x ? x.note : null);
          return comp;
        }
      });
      var table = new Sw.JTable(model);
      table.setDefaultRenderer(java.lang.String.class, renderer);
      table.setFillsViewportHeight(true);
      table.setRowHeight(20);
      var cm = table.getColumnModel();
      cm.getColumn(0).setMaxWidth(26); cm.getColumn(1).setPreferredWidth(52); cm.getColumn(1).setMaxWidth(70);
      cm.getColumn(2).setPreferredWidth(260); cm.getColumn(3).setPreferredWidth(140);
      var p = new Sw.JPanel(new Awt.BorderLayout(0, 2));
      var head = new Sw.JPanel(new Awt.BorderLayout(4, 0));
      head.add(label, Awt.BorderLayout.NORTH);
      head.add(new Sw.JLabel(tr("Search", "\u641C\u7D22", "\uAC80\uC0C9")), Awt.BorderLayout.WEST); head.add(search, Awt.BorderLayout.CENTER);
      p.add(head, Awt.BorderLayout.NORTH); p.add(new Sw.JScrollPane(table), Awt.BorderLayout.CENTER);
      var col = { kind: kind, title: title, panel: p, label: label, model: model, table: table, search: search,
                  set: function (r) { rows = r; model.fireTableDataChanged(); } };
      search.getDocument().addDocumentListener(new Sw.event.DocumentListener({
        insertUpdate: function () { fill(); }, removeUpdate: function () { fill(); }, changedUpdate: function () { fill(); }
      }));
      return col;
    }
    var cSa = column("sa", tr("Options (SALAPA)", null, "\uC635\uC158 (SALAPA)")), cHo = column("ho", tr("HO-words", null, "HO \uC6CC\uB4DC")), cE = column("e", tr("E-words", null, "E \uC6CC\uB4DC"));
    var lists = new Sw.JPanel(new Awt.GridLayout(1, 3, 6, 0));
    lists.add(cSa.panel); lists.add(cHo.panel); lists.add(cE.panel);

    // --- findings
    var findings = new Sw.JEditorPane("text/html", "");
    findings.setEditable(false);
    var split = new Sw.JSplitPane(Sw.JSplitPane.VERTICAL_SPLIT, lists, new Sw.JScrollPane(findings));
    split.setResizeWeight(0.72);
    root.add(split, Awt.BorderLayout.CENTER);

    // --- bottom: PsdZ check, Apply, Save
    var bottom = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.LEFT, 6, 2));
    var bCafd = new Sw.JButton(tr("Check CAFDs (PsdZ)", "\u68C0\u67E5 CAFD\uFF08PsdZ\uFF09", "CAFD \uD655\uC778 (PsdZ)")), bApply = new Sw.JButton(tr("Apply to E-Sys FA", "\u5E94\u7528\u5230 E-Sys FA", "E-Sys FA\uC5D0 \uC801\uC6A9")),
        bSave = new Sw.JButton(tr("Save FA as...", "FA \u53E6\u5B58\u4E3A...", "FA \uB2E4\uB978 \uC774\uB984\uC73C\uB85C \uC800\uC7A5...")), bRevert = new Sw.JButton(tr("Revert", "\u8FD8\u539F", "\uB418\uB3CC\uB9AC\uAE30"));
    bCafd.setToolTipText(tr("Calculate the target SVT for this FA with E-Sys's PsdZ and list CAFDs your psdzdata doesn't have", null, "E-Sys\uC758 PsdZ\uB85C \uC774 FA\uC758 \uBAA9\uD45C SVT\uB97C \uACC4\uC0B0\uD558\uACE0 psdzdata\uC5D0 \uC5C6\uB294 CAFD\uB97C \uBCF4\uC5EC\uC90D\uB2C8\uB2E4"));
    bApply.setToolTipText(tr("Hand the edited FA to E-Sys's FA editor (E-Sys marks it changed; save or write it in E-Sys as usual)", null, "\uC218\uC815\uD55C FA\uB97C E-Sys\uC758 FA \uD3B8\uC9D1\uAE30\uC5D0 \uB118\uAE41\uB2C8\uB2E4(E-Sys\uAC00 \uBCC0\uACBD\uB428\uC73C\uB85C \uD45C\uC2DC; \uC800\uC7A5\uACFC \uCC28\uB7C9 \uAE30\uB85D\uC740 \uD3C9\uC18C\uCC98\uB7FC E-Sys\uC5D0\uC11C)"));
    var status = new Sw.JLabel(" ");
    [bCafd, bApply, bSave, bRevert].forEach(function (b) { bottom.add(b); b.setEnabled(false); });
    bottom.add(status);
    root.add(bottom, Awt.BorderLayout.SOUTH);

    var psdzHtml = "";
    function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
    function render() {
      var colorOf = { bad: "#b42318", warn: "#b55a00", ok: "#0b7a3e", info: "#555560" };
      var icon = { bad: "\u2717", warn: "\u25B2", ok: "\u2713", info: "\u2022" };
      var html = (S.result ? S.result.items : []).map(function (it) {
        return "<div style='color:" + colorOf[it.level] + "'>" + icon[it.level] + " " + esc(it.text) + "</div>";
      }).join("") + psdzHtml;
      findings.setText("<html><body style='font-family:sans-serif;font-size:11px'>" + (html || "&nbsp;") + "</body></html>");
      findings.setCaretPosition(0);
    }

    function rowsFor(kind) {
      var d = tables(), st = S.st, out = [], seen = {};
      if (!st) return out;
      var t = d.types[st.tk], opts = t ? optionList(t.list) : null;
      var q = String(kind === "sa" ? cSa.search.getText() : kind === "ho" ? cHo.search.getText() : cE.search.getText()).trim().toLowerCase();
      function add(code, note, dim) {
        if (seen[code]) return;
        var c = d.codes[code], title = c ? c.title : "";
        if (q && code.toLowerCase().indexOf(q) < 0 && title.toLowerCase().indexOf(q) < 0) return;
        seen[code] = true;
        out.push({ code: code, title: title, note: note || "", dim: !!dim });
      }
      Object.keys(st[kind]).forEach(function (c) { add(c, kind === "sa" && opts && opts[c] ? noteOf(opts[c]) : ""); });
      if (kind === "sa" && opts) Object.keys(opts).forEach(function (c) { add(c, noteOf(opts[c])); });
      var showAll = !S.onlyThis || kind !== "sa" || !opts;
      if (showAll) {
        var list = st.series && d.series[st.series] ? d.series[st.series][kind === "sa" ? "SA" : kind === "ho" ? "HO" : "E"] || [] : [];
        list.forEach(function (c) { add(c, kind === "sa" && opts ? tf(tr("not listed for {tk}", null, "{tk}\uC5D0 \uBAA9\uB85D \uBC16"), ["tk", st.tk]) : "", kind === "sa" && !!opts); });
        if (kind === "sa")   // every option code in the tables (the FA->FP mapping only lists options the FP uses)
          Object.keys(d.codes).forEach(function (c) {
            var k = d.codes[c].kind;
            if (c.length === 3 && (!k || k.indexOf("SA") >= 0)) add(c, opts ? tf(tr("not listed for {tk}", null, "{tk}\uC5D0 \uBAA9\uB85D \uBC16"), ["tk", st.tk]) : "", !!opts);
          });
      }
      out.sort(function (a, b) {
        var sa = st[kind][a.code] ? 0 : 1, sb = st[kind][b.code] ? 0 : 1;
        return sa - sb || (a.code < b.code ? -1 : a.code > b.code ? 1 : 0);
      });
      return out;
    }
    function noteOf(rows) {
      return rows.map(function (r) { return flagText(r.flag) + (r.from || r.to ? " " + fmtYm(r.from) + "\u2013" + fmtYm(r.to) : ""); }).join("; ");
    }
    function counts() {
      cSa.label.setText("<html><b>" + cSa.title + "</b>  " + tf(tr("{n} in this FA", null, "\uC774 FA\uC5D0 {n}\uAC1C"), ["n", Object.keys(S.st.sa).length]) + "</html>");
      cHo.label.setText("<html><b>" + cHo.title + "</b>  " + tf(tr("{n} in this FA", null, "\uC774 FA\uC5D0 {n}\uAC1C"), ["n", Object.keys(S.st.ho).length]) + "</html>");
      cE.label.setText("<html><b>" + cE.title + "</b>  " + tf(tr("{n} in this FA", null, "\uC774 FA\uC5D0 {n}\uAC1C"), ["n", Object.keys(S.st.e).length]) + "</html>");
    }
    function fill() {
      if (!S.st) return;
      cSa.set(rowsFor("sa")); cHo.set(rowsFor("ho")); cE.set(rowsFor("e"));
      counts();
    }
    var timer = new Sw.Timer(250, function () { recheck(); });
    timer.setRepeats(false);
    function changed() { psdzHtml = ""; timer.restart(); bApply.setEnabled(!!S.logic); counts(); }
    function recheck() {
      if (!S.st) return;
      try { S.result = check(S.st); } catch (e) { S.result = { items: [{ level: "bad", text: tr("Check failed: ", null, "\uAC80\uC0AC \uC2E4\uD328: ") + e }], code: {} }; log("FA Helper check: " + e); }
      fill(); render();
    }
    function typeKeyItems(series) {
      var d = tables(), items = [];
      Object.keys(d.types).forEach(function (k) {
        var t = d.types[k];
        if (!series || t.main.indexOf(series) >= 0) items.push(k + "  " + describe(t));
      });
      items.sort();
      return items;
    }
    var loading = false;
    function load(list, id, logic, label) {
      loading = true;
      S.list = list; S.id = id; S.logic = logic; S.base = stateOf(id); S.st = stateOf(id);
      var d = tables(), t = d.types[S.st.tk];
      tkBox.setModel(new Sw.DefaultComboBoxModel(Java.to(typeKeyItems(S.st.series), "java.lang.Object[]")));
      tkBox.setSelectedItem(S.st.tk + (t ? "  " + describe(t) : ""));
      dateField.setText(S.st.tc);
      src.setText("<html><b>" + esc(label) + "</b>  " + tf(tr("main series {series}", null, "\uBA54\uC778 \uC2DC\uB9AC\uC988 {series}"), ["series", esc(S.st.series || "?")]) + "</html>");
      tkInfo.setText(t ? describe(t) + "   \u00B7   " + (t.sources.indexOf("I") >= 0 ? tr("option list from Open CAFD Map's tables", null, "Open CAFD Map \uD45C\uC758 \uC635\uC158 \uBAA9\uB85D") : tr("KIS class lists only", null, "KIS \uD074\uB798\uC2A4 \uBAA9\uB85D\uB9CC")) : " ");
      [bCafd, bSave, bRevert].forEach(function (b) { b.setEnabled(true); });
      bApply.setEnabled(false);
      psdzHtml = "";
      loading = false;
      recheck();
      // I-steps PsdZ offers for this FA (background: the first PsdZ call can take a moment)
      iStepBox.setModel(new Sw.DefaultComboBoxModel(Java.to([tr("(working...)", null, "(\uC791\uC5C5 \uC911...)")], "java.lang.Object[]")));
      new java.lang.Thread(function () {
        var steps = [];
        try { steps = possibleISteps(id); } catch (e) { log("FA Helper: I-steps: " + e); }
        Sw.SwingUtilities.invokeLater(function () {
          iStepBox.setModel(new Sw.DefaultComboBoxModel(Java.to(steps.length ? steps : [tr("(none from PsdZ)", null, "(PsdZ\uC5D0\uC11C \uC5C6\uC74C)")], "java.lang.Object[]")));
        });
      }).start();
    }
    function readFromEsys() {
      var ls = faLogics().filter(function (l) { return !!l.getModel(); }), lg = null;
      if (!ls.length) { status.setText(tr("E-Sys has no FA open: read or load one in Coding > Vehicle order (or the FA editor) first.", null, "E-Sys\uC5D0 \uC5F4\uB9B0 FA\uAC00 \uC5C6\uC2B5\uB2C8\uB2E4: \uBA3C\uC800 Coding > Vehicle order(\uB610\uB294 FA \uD3B8\uC9D1\uAE30)\uC5D0\uC11C FA\uB97C \uC77D\uAC70\uB098 \uBD88\uB7EC\uC624\uC138\uC694.")); return; }
      lg = ls[0];
      if (ls.length > 1) {      // FAs open in more than one module: ask which
        var names = ls.map(function (l, i) { return (i + 1) + ". " + moduleName(l) + " (" + (stateOf(activeId(l)).tk || "?") + ")"; });
        var pick = Sw.JOptionPane.showInputDialog(root, tr("E-Sys has an FA open in more than one place. Which one?", null, "E-Sys\uC5D0 FA\uAC00 \uC5EC\uB7EC \uACF3\uC5D0 \uC5F4\uB824 \uC788\uC2B5\uB2C8\uB2E4. \uC5B4\uB290 \uAC83\uC744 \uC4F8\uAE4C\uC694?"), tr("FA Helper", null, "FA \uB3C4\uC6B0\uBBF8"),
                                                  Sw.JOptionPane.QUESTION_MESSAGE, null, Java.to(names, "java.lang.Object[]"), names[0]);
        if (pick === null) return;
        lg = ls[names.indexOf(String(pick))];
      }
      var act = activeId(lg);
      if (!act) { status.setText(tr("E-Sys's FA list has no FA to use.", null, "E-Sys\uC758 FA \uBAA9\uB85D\uC5D0 \uC4F8 FA\uAC00 \uC5C6\uC2B5\uB2C8\uB2E4.")); return; }
      // work on a copy; its FA at the same position as E-Sys's active one
      var list = copyList(lg.getModel()), pos = Math.max(0, lg.getModel().getId().indexOf(act));
      load(list, list.getId().get(Math.min(pos, list.getId().size() - 1)), lg, tf(tr("E-Sys FA ({where})", null, "E-Sys FA ({where})"), ["where", moduleName(lg)]));
      status.setText(tf(tr("Read E-Sys's FA ({tk}, {n} options). Edits stay here until you Apply.", null, "E-Sys\uC758 FA\uB97C \uC77D\uC5C8\uC2B5\uB2C8\uB2E4 ({tk}, \uC635\uC158 {n}\uAC1C). \uC218\uC815\uD55C \uB0B4\uC6A9\uC740 \uC801\uC6A9\uD558\uAE30 \uC804\uAE4C\uC9C0 \uC5EC\uAE30\uC5D0\uB9CC \uB0A8\uC2B5\uB2C8\uB2E4."), ["tk", S.st.tk || "?", "n", Object.keys(S.st.sa).length]));
      log("FA Helper: read E-Sys's FA " + S.st.series + " " + S.st.tk);
    }
    function openFile() {
      var fc = new Sw.JFileChooser(FA_DIR && FA_DIR.exists() ? FA_DIR : null);
      fc.setFileFilter(new Sw.filechooser.FileNameExtensionFilter(tr("FA files (*.xml)", null, "FA \uD30C\uC77C (*.xml)"), "xml"));
      if (fc.showOpenDialog(root) !== Sw.JFileChooser.APPROVE_OPTION) return;
      try {
        var f = fc.getSelectedFile();
        var ctx = JB().JAXBContext.newInstance(Java.to([TFaList], "java.lang.Class[]"));
        var list = ctx.createUnmarshaller().unmarshal(new javax.xml.transform.stream.StreamSource(f), TFaList).getValue();
        if (!list.getId().size()) { status.setText(tr("That file has no FA.", null, "\uC774 \uD30C\uC77C\uC5D0\uB294 FA\uAC00 \uC5C6\uC2B5\uB2C8\uB2E4.")); return; }
        load(list, list.getId().get(0), null, String(f.getName()));
        var ls = faLogics();
        S.logic = ls.length ? ls[0] : null;          // Apply can still hand it to E-Sys's FA editor
        status.setText(tf(tr("Opened {name}.", null, "{name}\uC744(\uB97C) \uC5F4\uC5C8\uC2B5\uB2C8\uB2E4."), ["name", f.getName()]));
      } catch (e) { status.setText(tr("Could not open the FA: ", null, "FA\uB97C \uC5F4\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4: ") + e); }
    }
    function current() {
      var t = String(tkBox.getEditor().getItem() || "").trim().split(/\s+/)[0].toUpperCase();
      S.st.tk = t;
      S.st.tc = String(dateField.getText()).trim();
      S.st.ym = ymOf(S.st.tc);
    }
    tkBox.addActionListener(function () {
      if (loading || !S.st) return;
      current();
      var t = tables().types[S.st.tk];
      tkInfo.setText(t ? describe(t) + "   \u00B7   " + (t.sources.indexOf("I") >= 0 ? tr("option list from Open CAFD Map's tables", null, "Open CAFD Map \uD45C\uC758 \uC635\uC158 \uBAA9\uB85D") : tr("KIS class lists only", null, "KIS \uD074\uB798\uC2A4 \uBAA9\uB85D\uB9CC")) : tr("Type key not in the tables", null, "\uD45C\uC5D0 \uC5C6\uB294 \uD0C0\uC785 \uD0A4"));
      changed();
    });
    dateField.getDocument().addDocumentListener(new Sw.event.DocumentListener({
      insertUpdate: function () { if (!loading && S.st) { current(); changed(); } },
      removeUpdate: function () { if (!loading && S.st) { current(); changed(); } },
      changedUpdate: function () {}
    }));
    only.addActionListener(function () { S.onlyThis = only.isSelected(); fill(); });
    bRead.addActionListener(function () { try { readFromEsys(); } catch (e) { status.setText(tr("Could not read E-Sys's FA: ", null, "E-Sys\uC758 FA\uB97C \uC77D\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4: ") + e); log("FA Helper read: " + e); } });
    bOpen.addActionListener(function () { openFile(); });
    bRevert.addActionListener(function () {
      if (!S.base) return;
      S.st = JSON.parse(JSON.stringify(S.base));
      var tb = tables().types[S.st.tk];
      loading = true; dateField.setText(S.st.tc); tkBox.setSelectedItem(S.st.tk + (tb ? "  " + describe(tb) : "")); loading = false;
      psdzHtml = ""; bApply.setEnabled(false); recheck(); status.setText(tr("Back to the FA as read.", null, "\uC77D\uC5B4 \uC628 FA \uC0C1\uD0DC\uB85C \uB418\uB3CC\uB838\uC2B5\uB2C8\uB2E4."));
    });

    // Check CAFDs: target SVT for the edited FA; CAFDs not in psdzdata; which added option brought each one in
    bCafd.addActionListener(function () {
      if (!S.st || !S.id) return;
      current();
      var iStep = String(iStepBox.getSelectedItem() || "");
      if (!/^[A-Z0-9]{4}-\d\d-\d\d-\d{3}$/.test(iStep)) { status.setText(tr("No I-step from PsdZ for this FA.", null, "\uC774 FA\uC5D0 \uB300\uD55C PsdZ\uC758 I-step\uC774 \uC5C6\uC2B5\uB2C8\uB2E4.")); return; }
      bCafd.setEnabled(false); status.setText(tf(tr("Calculating the target SVT with PsdZ ({iStep})...", null, "PsdZ\uB85C \uBAA9\uD45C SVT \uACC4\uC0B0 \uC911 ({iStep})..."), ["iStep", iStep]));
      var st = JSON.parse(JSON.stringify(S.st)), base = S.base, list = S.list, pos = list.getId().indexOf(S.id);
      new java.lang.Thread(function () {
        var html = "", note = "";
        try {
          function idWith(s) { var l = copyList(list), id = l.getId().get(Math.max(0, pos)); applyState(id, s); return id; }
          var tgt = targetCafds(idWith(st), iStep), idx = cafds(), miss = [];
          Object.keys(tgt).forEach(function (k) {
            var x = tgt[k], have = idx[x.id];
            if (!have) miss.push({ x: x, why: tf(tr("CAFD {id} isn't in your psdzdata", null, "CAFD {id}\uC774(\uAC00) psdzdata\uC5D0 \uC5C6\uC2B5\uB2C8\uB2E4"), ["id", x.id.toUpperCase()]) });
            else if (have.indexOf(x.ver) < 0) miss.push({ x: x, why: tf(tr("CAFD {id} version {ver} isn't in your psdzdata (it has {have})", null, "CAFD {id} \uBC84\uC804 {ver}\uC774(\uAC00) psdzdata\uC5D0 \uC5C6\uC2B5\uB2C8\uB2E4(\uBCF4\uC720: {have})"), ["id", x.id.toUpperCase(), "ver", x.ver, "have", have.join(", ")]) });
          });
          // attribute: options added compared with the FA as read (up to 15, one PsdZ call each)
          var added = Object.keys(st.sa).filter(function (c) { return !base.sa[c]; }).slice(0, 15), cause = {};
          added.forEach(function (c) {
            var s2 = JSON.parse(JSON.stringify(st)); delete s2.sa[c];
            try {
              var t2 = targetCafds(idWith(s2), iStep);
              Object.keys(tgt).forEach(function (k) { if (!t2[k]) (cause[k] = cause[k] || []).push(c); });
            } catch (eA) {}
          });
          var n = Object.keys(tgt).length;
          html += "<div style='color:#2a5da8'>" + tf(tr("\u2022 PsdZ target SVT at {iStep}: {n} CAFDs in {m} ECUs.", null, "\u2022 {iStep}\uC758 PsdZ \uBAA9\uD45C SVT: ECU {m}\uAC1C, CAFD {n}\uAC1C."), ["iStep", esc(iStep), "n", n, "m", Object.keys(tgt).map(function (k) { return tgt[k].ecu; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).length]) + "</div>";
          miss.forEach(function (m) {
            var k = m.x.ecu + ":" + m.x.id;
            html += "<div style='color:#b42318'>\u2717 " + esc(m.x.ecu) + ": " + esc(m.why) +
                    (cause[k] ? " " + tf(tr("(needed because of {list})", null, "(\uD544\uC694 \uC6D0\uC778: {list})"), ["list", esc(cause[k].join(", "))]) : "") + ".</div>";
          });
          if (!miss.length) html += "<div style='color:#0b7a3e'>" + tr("\u2713 Every CAFD this FA needs is in your psdzdata.", null, "\u2713 \uC774 FA\uC5D0 \uD544\uC694\uD55C CAFD\uAC00 \uBAA8\uB450 psdzdata\uC5D0 \uC788\uC2B5\uB2C8\uB2E4.") + "</div>";
          else html += "<div style='color:#555560'>" + tr("\u2022 Usually an ECU your psdzdata doesn't carry for this I-step (e.g. coded with NCD 2.0 / newer data).", null, "\u2022 \uBCF4\uD1B5 \uC774 I-step\uC6A9\uC73C\uB85C psdzdata\uC5D0 \uC5C6\uB294 ECU\uC785\uB2C8\uB2E4(\uC608: NCD 2.0/\uCD5C\uC2E0 \uB370\uC774\uD130\uB85C \uCF54\uB529).") + "</div>";
          note = tf(tr("{n} CAFD(s) missing from psdzdata.", null, "psdzdata\uC5D0 \uC5C6\uB294 CAFD {n}\uAC1C."), ["n", miss.length]);
          log("FA Helper: target SVT " + st.tk + " @ " + iStep + ": " + n + " CAFDs, " + miss.length + " not in psdzdata");
        } catch (e) {
          var msg = String(e);
          html = "<div style='color:#b42318'>" + tr("\u2717 PsdZ couldn't calculate a target SVT: ", null, "\u2717 PsdZ\uAC00 \uBAA9\uD45C SVT\uB97C \uACC4\uC0B0\uD558\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4: ") + esc(msg.replace(/^.*Exception: /, "").substring(0, 300)) + "</div>";
          if (/C019/.test(msg)) html += "<div style='color:#555560'>" + tr("\u2022 C019 usually means your psdzdata doesn't know this type key at this I-step.", null, "\u2022 C019\uB294 \uBCF4\uD1B5 psdzdata\uAC00 \uC774 I-step\uC5D0\uC11C \uC774 \uD0C0\uC785 \uD0A4\uB97C \uBAA8\uB978\uB2E4\uB294 \uB73B\uC785\uB2C8\uB2E4.") + "</div>";
          note = tr("PsdZ check failed.", null, "PsdZ \uD655\uC778 \uC2E4\uD328.");
        }
        Sw.SwingUtilities.invokeLater(function () { psdzHtml = html; render(); status.setText(note); bCafd.setEnabled(true); });
      }).start();
    });

    // Apply: E-Sys's FA editor gets a copy of its document with this FA edited (E-Sys marks it changed)
    bApply.addActionListener(function () {
      if (!S.st || !S.logic) return;
      if (h.applyEnabled === false) { status.setText(h.applyOffReason || tr("Apply is off on this E-Sys version.", null, "\uC774 E-Sys \uBC84\uC804\uC5D0\uC11C\uB294 \uC801\uC6A9\uC774 \uAEBC\uC838 \uC788\uC2B5\uB2C8\uB2E4.")); return; }
      current();
      try {
        var model = S.logic.getModel(), list = model ? copyList(model) : copyList(S.list);
        var ids = list.getId(), target = null;
        var act = model ? activeId(S.logic) : null, pos = model && act ? model.getId().indexOf(act) : 0;
        target = ids.get(Math.max(0, Math.min(pos, ids.size() - 1)));
        applyState(target, S.st);
        S.logic.setModel(list);
        try { S.logic.activate(target); } catch (eA) {}
        // show it in E-Sys's editor the way E-Sys shows a changed document ("updated, not saved")
        faLogics();
        var fh = fileHandling.get(S.logic);
        if (fh) fh.openUpdated();
        else log("FA Helper apply: no editor view found for the FA; E-Sys has the new FA but may show the old one until reopened");
        S.list = copyList(list); S.id = S.list.getId().get(Math.max(0, Math.min(pos, S.list.getId().size() - 1)));
        S.base = stateOf(S.id);
        bApply.setEnabled(false);
        status.setText(tr("Applied to E-Sys's FA. Save it or write it in E-Sys as usual.", null, "E-Sys\uC758 FA\uC5D0 \uC801\uC6A9\uD588\uC2B5\uB2C8\uB2E4. \uC800\uC7A5\uC774\uB098 \uCC28\uB7C9 \uAE30\uB85D\uC740 \uD3C9\uC18C\uCC98\uB7FC E-Sys\uC5D0\uC11C \uD558\uC138\uC694."));
        log("FA Helper: applied FA " + S.st.tk + " (" + Object.keys(S.st.sa).length + " options) to E-Sys's " + moduleName(S.logic));
      } catch (e) {
        status.setText(tf(tr("Apply failed: {err}. Use Save FA as... and load the file in E-Sys instead.", null, "\uC801\uC6A9 \uC2E4\uD328: {err}. \uB300\uC2E0 'FA \uB2E4\uB978 \uC774\uB984\uC73C\uB85C \uC800\uC7A5...'\uC73C\uB85C \uC800\uC7A5\uD55C \uD30C\uC77C\uC744 E-Sys\uC5D0\uC11C \uBD88\uB7EC\uC624\uC138\uC694."), ["err", e]));
        log("FA Helper apply failed: " + e);
      }
    });

    bSave.addActionListener(function () {
      if (!S.st) return;
      current();
      var fc = new Sw.JFileChooser(FA_DIR && FA_DIR.exists() ? FA_DIR : null);
      fc.setSelectedFile(new File(FA_DIR && FA_DIR.exists() ? FA_DIR : new File("."), "FA_" + S.st.series + "_" + S.st.tk + "_edited.xml"));
      fc.setFileFilter(new Sw.filechooser.FileNameExtensionFilter(tr("FA files (*.xml)", null, "FA \uD30C\uC77C (*.xml)"), "xml"));
      if (fc.showSaveDialog(root) !== Sw.JFileChooser.APPROVE_OPTION) return;
      var out = fc.getSelectedFile();
      if (!/\.xml$/i.test(String(out.getName()))) out = new File(out.getPath() + ".xml");
      try {
        var l = copyList(S.list), id = l.getId().get(Math.max(0, S.list.getId().indexOf(S.id)));
        applyState(id, S.st);
        var ctx = JB().JAXBContext.newInstance(Java.to([TFaList], "java.lang.Class[]"));
        var m = ctx.createMarshaller();
        m.setProperty(JB().Marshaller.JAXB_FORMATTED_OUTPUT, java.lang.Boolean.TRUE);
        m.marshal(faListElement(l), out);
        status.setText(tf(tr("Saved to {path}. Load it in E-Sys's FA editor or Coding.", null, "{path}\uC5D0 \uC800\uC7A5\uD588\uC2B5\uB2C8\uB2E4. E-Sys\uC758 FA \uD3B8\uC9D1\uAE30\uB098 Coding\uC5D0\uC11C \uBD88\uB7EC\uC624\uC138\uC694."), ["path", out]));
      } catch (e) { status.setText(tr("Could not save: ", null, "\uC800\uC7A5\uD558\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4: ") + e); }
    });

    try { tables(); } catch (e) {
      status.setText(tf(tr("Open CAFD Map's FA tables are missing ({dir}): use Check for updates in OpenLauncher.", null, "Open CAFD Map\uC758 FA \uD45C\uAC00 \uC5C6\uC2B5\uB2C8\uB2E4({dir}): OpenLauncher\uC5D0\uC11C '\uC5C5\uB370\uC774\uD2B8 \uD655\uC778'\uC744 \uC0AC\uC6A9\uD558\uC138\uC694."), ["dir", DATA]));
      log("FA Helper: tables not loaded: " + e);
    }
    render();
    return root;
  }

  return { build: build, check: check, tables: tables, optionList: optionList,
           // for headless tests
           _: { copyList: copyList, applyState: applyState, stateOf: stateOf, targetCafds: targetCafds,
                possibleISteps: possibleISteps, cafds: cafds, faLogics: faLogics } };
});
