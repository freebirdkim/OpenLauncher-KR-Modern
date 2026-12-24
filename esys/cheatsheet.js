// Cheat Sheet window (OpenLauncher section in E-Sys): E-Sys's own FDL Editor on the left, community and local cheat
// sheets on the right, each entry checked against the CAFD version open in the editor.
//
//   Go to   selects the entry's function in the FDL tree.
//   Apply   picks the entry's value in the FDL editor through E-Sys's own FDLController.setValue, exactly like choosing it
//           from the value list by hand. Only the editor's open NCD changes; saving and coding stay with E-Sys and you.
//
// Loaded by tools.js. The FDL Editor is E-Sys's real module (same view object); this file only docks a pane next to it.
(function (h) {
  var tr = h.tr;
  function tf(template, pairs) {   // fill {name} placeholders (same template string for every language)
    var s = template;
    for (var i = 0; i < pairs.length; i += 2) s = s.split("{" + pairs[i] + "}").join(String(pairs[i + 1]));
    return s;
  }
  var File = java.io.File;
  var Sw = javax.swing;
  var Awt = java.awt;
  var log = h.log;

  var GREEN = new Awt.Color(0x0B, 0x7A, 0x3E), BLUE = new Awt.Color(0x2A, 0x5D, 0xA8),
      ORANGE = new Awt.Color(0xB5, 0x5A, 0x00), RED = new Awt.Color(0xB4, 0x23, 0x18);
  var STATUS = {
    ok:      { text: "\u2713 compatible", ko: "\u2713 \uD638\uD658", color: GREEN },
    set:     { text: "\u25CF already set", ko: "\u25CF \uC774\uBBF8 \uC124\uC815\uB428", color: BLUE },
    partial: { text: "\u25D0 partly compatible", ko: "\u25D0 \uBD80\uBD84 \uD638\uD658", color: ORANGE },
    custom:  { text: "\u270E custom value", ko: "\u270E \uC0AC\uC6A9\uC790 \uC9C0\uC815 \uAC12", color: ORANGE },
    nofunc:  { text: "\u2717 not in this version", ko: "\u2717 \uC774 \uBC84\uC804\uC5D0 \uC5C6\uC74C", color: RED },
    noval:   { text: "\u2717 value not in this version", ko: "\u2717 \uC774 \uBC84\uC804\uC5D0 \uC5C6\uB294 \uAC12", color: RED },
    bad:     { text: "\u2717 not for this version", ko: "\u2717 \uC774 \uBC84\uC804\uC6A9 \uC544\uB2D8", color: RED }
  };
  function stText(s) { return tr(STATUS[s].text, null, STATUS[s].ko); }
  var KIND_KO = { "community (GPL-3.0)": "\uCEE4\uBBA4\uB2C8\uD2F0 (GPL-3.0)", "contributed": "\uAE30\uC5EC\uB428", "local": "\uB85C\uCEEC" };
  function kindText(k) { return tr(k, null, KIND_KO[k] || k); }

  // ------------------------------------------------------------------ cheat sheets
  var sheetsByCafd = null;   // cafd id -> [code]; code = {sheet, kind, author, desc, steps: [{addr,start,end,mask,value,comment}]}
  var sheetCount = 0;

  function normMask(m) {
    var s = String(m || "").trim();
    if (/^[01]+b$/i.test(s)) return s.toLowerCase();
    if (/^[0-9a-f]{1,2}$/i.test(s)) { var b = parseInt(s, 16).toString(2); while (b.length < 8) b = "0" + b; return b + "b"; }
    return s.toLowerCase();
  }

  function xmlFiles(dir) {
    var out = [], d = new File(dir);
    var kids = d.listFiles();
    if (!kids) return out;
    java.util.Arrays.sort(kids);
    for (var i = 0; i < kids.length; i++) if (kids[i].isFile() && /\.xml$/i.test(String(kids[i].getName()))) out.push(kids[i]);
    return out;
  }

  function allXml(dir) {
    var out = [], stack = [new File(dir)];
    while (stack.length) {
      var d = stack.pop(), kids = d.listFiles();
      if (!kids) continue;
      java.util.Arrays.sort(kids);
      for (var i = 0; i < kids.length; i++) {
        if (kids[i].isDirectory()) { if (String(kids[i].getName()) !== "untrimmed") stack.push(kids[i]); }
        else if (/\.xml$/i.test(String(kids[i].getName()))) out.push(kids[i]);
      }
    }
    return out;
  }

  function loadSheets() {
    sheetsByCafd = {};
    sheetCount = 0;
    var sources = [];
    if (h.contribDir) allXml(h.contribDir).forEach(function (f) {
      var community = String(f.getParentFile().getName()) === "community-cheatsheets";
      sources.push({ f: f, kind: community ? "community (GPL-3.0)" : "contributed" });
    });
    if (h.localDir) xmlFiles(h.localDir).forEach(function (f) { sources.push({ f: f, kind: "local" }); });
    var dbf = javax.xml.parsers.DocumentBuilderFactory.newInstance();
    for (var i = 0; i < sources.length; i++) {
      try {
        var doc = dbf.newDocumentBuilder().parse(sources[i].f);
        var root = doc.getDocumentElement();
        if (String(root.getTagName()) !== "FDL") continue;
        sheetCount++;
        var sheet = String(sources[i].f.getName()).replace(/\.xml$/i, "");
        var cafds = root.getElementsByTagName("cafd");
        for (var c = 0; c < cafds.getLength(); c++) {
          var ce = cafds.item(c);
          var cid = String(ce.getAttribute("id")).toUpperCase();
          while (cid.length < 8) cid = "0" + cid;
          if (!/^[0-9A-F]{8}$/.test(cid)) continue;
          var codes = ce.getElementsByTagName("code");
          for (var k = 0; k < codes.getLength(); k++) {
            var code = codes.item(k);
            var steps = [];
            var groups = code.getElementsByTagName("group");
            for (var g = 0; g < groups.getLength(); g++) {
              var ge = groups.item(g);
              var addr = String(ge.getAttribute("id")).toUpperCase();
              var fns = ge.getElementsByTagName("function");
              for (var f = 0; f < fns.getLength(); f++) {
                var fe = fns.item(f);
                var st = parseInt(fe.getAttribute("start"), 10), en = parseInt(fe.getAttribute("end"), 10);
                if (isNaN(st)) continue;
                steps.push({ addr: addr, start: st, end: isNaN(en) ? st : en, mask: normMask(fe.getAttribute("mask") || "FF"),
                             value: String(fe.getTextContent()).trim(), comment: String(fe.getAttribute("comment") || "") });
              }
            }
            if (!steps.length) continue;
            (sheetsByCafd[cid] || (sheetsByCafd[cid] = [])).push({
              sheet: sheet, kind: sources[i].kind, author: String(ce.getAttribute("author") || sheet),
              desc: String(code.getAttribute("description") || tr("(no description)", null, "(\uC124\uBA85 \uC5C6\uC74C)")), steps: steps });
          }
        }
      } catch (e) {
        log("Cheat Sheet: skipped " + sources[i].f.getName() + ": " + e);
      }
    }
    log("Cheat Sheet: " + sheetCount + " sheets loaded (" + Object.keys(sheetsByCafd).length + " CAFD ids)");
  }

  // ------------------------------------------------------------------ the CAFD open in the FDL editor
  function tvalueHex(tval) {
    if (!tval) return "";
    var uvs = tval.getUnitVal();
    if (!uvs) return "";
    var s = "";
    for (var i = 0; i < uvs.size(); i++) {
      var b = uvs.get(i).getValue();
      if (!b) continue;
      for (var j = 0; j < b.length; j++) { var x = (b[j] & 0xFF).toString(16).toUpperCase(); s += x.length < 2 ? "0" + x : x; }
    }
    return s;
  }
  function padHex(s, n) { s = String(s || "").toUpperCase(); while (s.length < n) s = "0" + s; return s; }
  function cn(o) { return o ? String(o.getClass().getName()) : ""; }
  function uoOf(node) { try { return node.getUserObjectNoWrapper(); } catch (e) { return node.getUserObject(); } }

  // BMW / community value name from a label: "wert_02 nicht_aktiv [default]" -> "nicht_aktiv"
  function valueName(label) {
    var m = /^\*?\s*wert_\d+\s+(.*?)(\s*\[[^\]]*\])?$/.exec(String(label || ""));
    return m ? m[1] : String(label || "").replace(/\s*\[[^\]]*\]$/, "");
  }
  function normName(s) { return String(s || "").toLowerCase().replace(/[\s_]+/g, "_").replace(/^_|_$/g, ""); }

  function findTree(comp) {
    if (!comp) return null;
    if (comp instanceof Sw.JTree) {
      try { var r = comp.getModel().getRoot(); if (r && /caf1\.Caf1$/.test(cn(uoOf(r)))) return comp; } catch (e) {}
    }
    if (comp instanceof Awt.Container) {
      var kids = comp.getComponents();
      for (var i = 0; i < kids.length; i++) { var t = findTree(kids[i]); if (t) return t; }
    }
    return null;
  }

  // Index the open CAFD: "ADDR|start|end|mask" -> function tree node.
  function indexCaf(tree) {
    var root = tree.getModel().getRoot();
    var caf = uoOf(root);
    var ident = caf.getSweHeader() ? caf.getSweHeader().getCafIdent() : null;
    var res = { caf: caf, cid: ident ? padHex(ident.getId(), 8) : "?", ver: ident ? padHex(ident.getMainVersion(), 3) + "_" +
                padHex(ident.getSubVersion(), 3) + "_" + padHex(ident.getPatchVersion(), 3) : "?",
                ecu: caf.getSweHeader() ? String(caf.getSweHeader().getEcuName()) : "", fns: {} };
    for (var i = 0; i < root.getChildCount(); i++) {
      var data = root.getChildAt(i);
      if (!/caf1\.TData$/.test(cn(uoOf(data)))) continue;
      for (var d = 0; d < data.getChildCount(); d++) {
        var dgn = data.getChildAt(d), dg = uoOf(dgn);
        if (!dg || !dg.getAddress) continue;
        var addr = String(dg.getAddress()).toUpperCase();
        for (var c = 0; c < dgn.getChildCount(); c++) {
          var list = dgn.getChildAt(c);
          for (var f = 0; f < list.getChildCount(); f++) {
            var fnode = list.getChildAt(f), fn = uoOf(fnode);
            if (!fn || !fn.getStorageInfo) continue;
            var si = fn.getStorageInfo();
            var st = si && si.getStart() ? si.getStart().intValue() : 0;
            var en = si && si.getEnd() ? si.getEnd().intValue() : st;
            var mk = si && si.getMask() && si.getMask().getValue() ? normMask(si.getMask().getValue()) : "11111111b";
            res.fns[addr + "|" + st + "|" + en + "|" + mk] = { node: fnode, fn: fn, addr: addr, group: String(dg.getName() || "") };
          }
        }
      }
    }
    return res;
  }

  // One cheat-sheet step against the open CAFD.
  // Cheat-sheet value as hex: "07", "0x07", or a byte list like "04, 52, 44" / "04 52 44" (whole records such as Lmm1).
  // Anything else (aktiv, nicht_aktiv) is a value name. Returns null for names.
  function sheetHex(v) {
    var t = String(v || "").trim();
    if (/^[0-9A-Fa-f]{1,2}([\s,;]+[0-9A-Fa-f]{1,2})+$/.test(t))
      return t.split(/[\s,;]+/).map(function (b) { return b.length < 2 ? "0" + b : b; }).join("").toUpperCase();
    t = t.replace(/^0x/i, "");
    return /^[0-9A-Fa-f]+$/.test(t) ? t.toUpperCase() : null;
  }
  // Long values (whole records) are shown shortened: "04 52 44 64 00 00 ... (252 bytes)"
  function showHex(hx) {
    hx = String(hx || "");
    if (hx.length <= 16) return hx;
    return hx.substring(0, 12).replace(/(..)/g, "$1 ") + tf(tr("... ({n} bytes)", null, "... ({n}\uBC14\uC774\uD2B8)"), ["n", hx.length / 2]);
  }

  function checkStep(ix, s) {
    var hit = ix.fns[s.addr + "|" + s.start + "|" + s.end + "|" + s.mask];
    var r = { step: s, hit: hit, cp: null, status: "nofunc", fname: "", current: "", target: s.value };
    if (!hit) return r;
    r.fname = stripStorageTag(hit.fn.getName());   // the FDL tree name carries the Storage Info tag (v2.1.1): keep the table clean
    var interp = hit.fn.getInterpretation();
    var curHex = interp ? tvalueHex(interp.getValues()) : "";
    r.current = showHex(curHex) + (interp && interp.getParamName() ? "  " + interp.getParamName() : "");
    var cps = hit.fn.getCondParam(), hexv = sheetHex(s.value), want = normName(s.value);
    for (var i = 0; cps && i < cps.size(); i++) {
      var cp = cps.get(i), hx = tvalueHex(cp.getValues()), pn = String(cp.getParamName() || "");
      if ((hexv !== null && padHex(hexv, hx.length) === hx) ||
          (hexv === null && (normName(valueName(pn)) === want || normName(pn) === want))) {
        r.cp = cp; r.cpHex = hx;
        break;
      }
    }
    if (r.cp) {
      r.target = showHex(r.cpHex) + "  " + r.cp.getParamName();
      r.status = r.cpHex === curHex ? "set" : "ok";
      return r;
    }
    if (hexv === null) { r.status = "noval"; return r; }
    // a raw value that isn't one of the function's werte: applied through E-Sys's raw value field (Werte=)
    var nBytes = s.end - s.start + 1;
    if (s.end > s.start && hexv.length !== nBytes * 2) {
      r.status = "noval";
      r.target = showHex(hexv) + tf(tr("  ({have} bytes, the function has {need})", null, "  ({have}\uBC14\uC774\uD2B8, \uC774 \uD568\uC218\uB294 {need}\uBC14\uC774\uD2B8)"), ["have", hexv.length / 2, "need", nBytes]);
      return r;
    }
    r.customHex = s.end > s.start ? hexv : padHex(hexv, Math.max(2, curHex.length || 2));
    r.target = showHex(r.customHex) + "  " + tr("(custom value)", null, "(\uC0AC\uC6A9\uC790 \uC9C0\uC815 \uAC12)");
    r.status = r.customHex === curHex ? "set" : "custom";
    return r;
  }

  function checkCode(ix, code) {
    var rs = code.steps.map(function (s) { return checkStep(ix, s); });
    var n = rs.length, set = 0, bad = 0, custom = 0;
    rs.forEach(function (r) {
      if (r.status === "set") set++;
      else if (r.status === "custom") custom++;
      else if (r.status !== "ok") bad++;
    });
    var st = bad === n ? "bad" : set === n ? "set" : bad > 0 ? "partial" : (custom > 0 && custom === n - set) ? "custom" : "ok";
    return { code: code, results: rs, status: st };
  }

  // ------------------------------------------------------------------ FDL editor access (E-Sys's own controller)
  // The controller whose setValue(AttributeWrapper, value) sets a value like an edit by hand: the FDL module's
  // FDLController up to E-Sys 25.x (getFDLController()); from 26.04 on, the FdlTreeController the FDL module
  // (FdlEditorController) keeps in its private field fdlTreeController, with the same setValue.
  function fdlController() {
    var ctl = h.cls("com.bmw.esys.gui.control.EsysController");
    var inst = h.field(null, ctl, "instance").get(null);
    var mc = inst.getCachedModules().get("FDLEditor");
    if (!mc) return null;
    if (typeof mc.getFDLController === "function") return mc.getFDLController();
    for (var c = mc.getClass(); c !== null; c = c.getSuperclass()) {
      try {
        var f = c.getDeclaredField("fdlTreeController");
        f.setAccessible(true);
        return f.get(mc);
      } catch (eF) {}
    }
    return null;
  }

  function goTo(tree, node) {
    var path = new Sw.tree.TreePath(node.getPath());
    tree.expandPath(path);
    tree.setSelectionPath(path);
    tree.scrollPathToVisible(path);
  }

  // Choose the step's value in the FDL editor: select the "Ausgelesen" value node and call FDLController.setValue with the
  // werte name, the same call E-Sys makes when the value is picked from its drop-down list.
  function applyStep(tree, r) {
    var fnode = r.hit.node, enumNode = null;
    for (var i = 0; i < fnode.getChildCount() && !enumNode; i++) {
      var c = fnode.getChildAt(i);
      if (!/TInterpretations$/.test(cn(uoOf(c)))) continue;
      for (var j = 0; j < c.getChildCount(); j++) {
        var w = c.getChildAt(j).getUserObject();
        if (/AttributeWrapper$/.test(cn(w)) && /SimpleEnumerationFormat$/.test(cn(w.getFormat()))) { enumNode = c.getChildAt(j); break; }
      }
    }
    if (!enumNode) throw tf(tr("no value selector for {name}", null, "{name}\uC758 \uAC12 \uC120\uD0DD\uAE30\uB97C \uCC3E\uC744 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4"), ["name", r.fname]);
    var name = String(r.cp.getParamName());
    var cps = r.hit.fn.getCondParam();
    for (var k = 0; k < cps.size(); k++)
      if (cps.get(k) !== r.cp && String(cps.get(k).getParamName()) === name && tvalueHex(cps.get(k).getValues()) !== r.cpHex)
        throw tf(tr("two values of {name} share the name '{value}'; pick it by hand", null, "{name}\uC758 \uAC12 \uB450 \uAC1C\uAC00 \uC774\uB984 '{value}'\uC744(\uB97C) \uAC19\uC774 \uC501\uB2C8\uB2E4. \uC9C1\uC811 \uACE0\uB974\uC138\uC694"), ["name", r.fname, "value", name]);
    var path = new Sw.tree.TreePath(enumNode.getPath());
    tree.expandPath(path.getParentPath());
    tree.setSelectionPath(path);
    fdlController().setValue(enumNode.getUserObject(), name);
    tree.getModel().nodeChanged(enumNode);
    tree.scrollPathToVisible(path);
  }

  // Custom value: set the "Ausgelesen" raw value (Werte=) with a TValue parsed by E-Sys's own TValueFormat, through
  // FDLController.setValue like an edit by hand. The parsed value is checked byte for byte before it's set.
  function applyCustom(tree, r) {
    var fnode = r.hit.node, wrapNode = null;
    for (var i = 0; i < fnode.getChildCount() && !wrapNode; i++) {
      var c = fnode.getChildAt(i);
      if (!/TInterpretations$/.test(cn(uoOf(c)))) continue;
      for (var j = 0; j < c.getChildCount(); j++) {
        var w = c.getChildAt(j).getUserObject();
        if (/AttributeWrapper$/.test(cn(w)) && /TValueFormat$/.test(cn(w.getFormat()))) { wrapNode = c.getChildAt(j); break; }
      }
    }
    if (!wrapNode) throw tf(tr("no raw value field for {name}", null, "{name}\uC758 \uC6D0\uC2DC \uAC12 \uC785\uB825\uCE78\uC774 \uC5C6\uC2B5\uB2C8\uB2E4"), ["name", r.fname]);
    var wrapper = wrapNode.getUserObject(), fmt = wrapper.getFormat();
    // write the value the way this format writes values (same separator between bytes)
    var sample = String(fmt.format(wrapper.getValue()) || "");
    var sepM = /[0-9A-Fa-f]{2}([^0-9A-Fa-f]+)[0-9A-Fa-f]{2}/.exec(sample);
    var sep = sepM ? sepM[1] : "";
    var bytes = r.customHex.match(/../g);
    // FDLController.setValue only takes text (what you'd type); E-Sys parses it with this same format
    var text = null, tried = [bytes.join(sep), bytes.join(" "), bytes.join(""), bytes.join(", ")];
    for (var t = 0; t < tried.length && text === null; t++) {
      try { if (tvalueHex(fmt.parseObject(tried[t])) === r.customHex) text = tried[t]; } catch (eP) {}
    }
    if (text === null) throw tf(tr("E-Sys did not accept the value for {name}", null, "E-Sys\uAC00 {name}\uC758 \uAC12\uC744 \uBC1B\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4"), ["name", r.fname]);
    var path = new Sw.tree.TreePath(wrapNode.getPath());
    tree.expandPath(path.getParentPath());
    tree.setSelectionPath(path);
    fdlController().setValue(wrapper, text);
    if (tvalueHex(r.hit.fn.getInterpretation().getValues()) !== r.customHex) throw tf(tr("E-Sys did not take the value for {name}", null, "E-Sys\uAC00 {name}\uC758 \uAC12\uC744 \uC801\uC6A9\uD558\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4"), ["name", r.fname]);
    var parent = wrapNode.getParent();
    for (var k = 0; k < parent.getChildCount(); k++) tree.getModel().nodeChanged(parent.getChildAt(k));
    tree.getModel().nodeChanged(parent);
    tree.scrollPathToVisible(path);
  }

  // ------------------------------------------------------------------ cheat-key XML copy (modern v2.1)
  // Select a function in the FDL editor tree (or a cheat-sheet step) and copy its cheat-sheet XML:
  //   <function start="2" end="2" mask="00000010b" comment="NAME">01</function>
  // "Copy with group" wraps it in <group id="3000">...</group>, the shape loadSheets() reads.
  function xmlEscape(s) {
    return String(s === null || s === undefined ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  // agent.js (Storage Info) appends " | [group=3000, start=2, end=2, mask=00000010b]" to function comments and
  // " [3503 | 2-2 | 00000010b]" to the function name shown in the FDL tree: drop both forms.
  function stripStorageTag(s) {
    return String(s || "")
      .replace(/\s*\|\s*\[\s*group\s*=[^\]]*\]/gi, "").replace(/\[\s*group\s*=[^\]]*\]/gi, "")
      .replace(/\s*\[\s*[0-9A-Fa-f]{1,8}\s*\|\s*\d+\s*-\s*\d+\s*\|\s*[01]+b\s*\]/g, "")
      .replace(/\s*\|\s*$/g, "").trim();
  }
  function xmlComment(name, comment) {
    name = stripStorageTag(name);
    comment = stripStorageTag(comment).replace(/[\r\n\t]+/g, " ").replace(/\s{2,}/g, " ").trim();
    if (!name) return comment;
    if (!comment || comment === name) return name;
    if (comment.indexOf(name) === 0) return comment;
    return name + " - " + comment;
  }
  // Current value for the XML: the value name when exactly one of this function's values matches (aktiv,
  // nicht_aktiv, ...), otherwise the hex bytes ("01", or "04, 52, 44" for a multi-byte function).
  function xmlValue(fn) {
    var interp = fn ? fn.getInterpretation() : null;
    var hex = interp ? tvalueHex(interp.getValues()) : "";
    if (!hex) return "";
    if (hex.length > 2) return hex.match(/../g).join(", ");
    hex = padHex(hex, 2);
    var cps = fn.getCondParam(), found = null, dup = false;
    for (var i = 0; cps && i < cps.size(); i++) {
      var cp = cps.get(i);
      if (tvalueHex(cp.getValues()) !== hex) continue;
      var nm = valueName(cp.getParamName()).trim();
      if (!nm || sheetHex(nm) !== null) continue;        // a hex-looking label is no value name
      if (found !== null && found !== nm) dup = true;
      found = nm;
    }
    return (found !== null && !dup) ? found : hex;
  }
  function functionXml(info) {
    return '<function start="' + info.start + '" end="' + info.end + '" mask="' + xmlEscape(info.mask) +
           '" comment="' + xmlEscape(info.comment || "") + '">' + xmlEscape(info.value || "") + "</function>";
  }
  function cheatXml(info, withGroup) {
    if (!withGroup) return functionXml(info);
    return '<group id="' + xmlEscape(info.addr || "") + '">\r\n  ' + functionXml(info) + "\r\n</group>";
  }
  // Function of the FDL editor tree's selection (a value node under a function counts for that function).
  function selectedFunction(tree) {
    if (!tree) return null;
    var path = null;
    try { path = tree.getSelectionPath(); } catch (eP) {}
    if (!path) return null;
    var fn = null, at = -1;
    for (var k = path.getPathCount() - 1; k >= 0 && !fn; k--) {
      var u = uoOf(path.getPathComponent(k));
      if (u && u.getStorageInfo) { fn = u; at = k; }
    }
    if (!fn) return null;
    var si = fn.getStorageInfo();
    var st = si && si.getStart() ? si.getStart().intValue() : 0;
    var en = si && si.getEnd() ? si.getEnd().intValue() : st;
    var mk = si && si.getMask() && si.getMask().getValue() ? normMask(si.getMask().getValue()) : "11111111b";
    var addr = "";
    for (var i = at - 1; i >= 0 && !addr; i--) {
      var g = uoOf(path.getPathComponent(i));
      if (g && g.getAddress) addr = String(g.getAddress()).toUpperCase();
    }
    return { addr: addr, start: st, end: en, mask: mk, comment: xmlComment(fn.getName(), fn.getComment()),
             value: xmlValue(fn), fromTree: true };
  }
  // Step of the selected cheat-sheet entry (used when the FDL tree selection is not a function).
  function selectedStepInfo(state, row) {
    if (!state || !state.sel) return null;
    var r = state.sel.results[row >= 0 ? row : 0];
    if (!r) return null;
    var s = r.step;
    if (r.hit && r.hit.fn) {
      var fn = r.hit.fn;
      return { addr: String(r.hit.addr || s.addr || "").toUpperCase(), start: s.start, end: s.end, mask: s.mask,
               comment: xmlComment(fn.getName(), fn.getComment()), value: xmlValue(fn), fromTree: false };
    }
    return { addr: String(s.addr || "").toUpperCase(), start: s.start, end: s.end, mask: s.mask,
             comment: s.comment || "", value: String(s.value || "").trim(), fromTree: false };
  }
  function copyToClipboard(text) {
    var StringSelection = Java.type("java.awt.datatransfer.StringSelection");
    Awt.Toolkit.getDefaultToolkit().getSystemClipboard().setContents(new StringSelection(text), null);
  }

  // ------------------------------------------------------------------ the pane
  var ui = null;

  function buildPane() {
    var p = new Sw.JPanel(new Awt.BorderLayout(0, 4));
    p.setBorder(Sw.BorderFactory.createEmptyBorder(4, 4, 4, 4));
    p.setMinimumSize(new Awt.Dimension(320, 100));

    var head = new Sw.JPanel(new Awt.GridBagLayout());
    head.setBorder(Sw.BorderFactory.createTitledBorder(tr("Cheat sheets (Open CAFD Map)", "\u901F\u67E5\u8868\uFF08Open CAFD Map\uFF09", "\uCE58\uD2B8\uC2DC\uD2B8 (Open CAFD Map)")));
    var GBC = Awt.GridBagConstraints;
    function gbc(x, y, wx, w) {
      var c = new GBC(); c.gridx = x; c.gridy = y; c.weightx = wx; c.gridwidth = w || 1;
      c.fill = wx ? GBC.HORIZONTAL : GBC.NONE; c.anchor = GBC.WEST; c.insets = new Awt.Insets(2, 4, 2, 4); return c;
    }
    var info = new Sw.JLabel(tr("Load an NCD (or CAF) in the FDL editor on the left.", "\u8BF7\u5728\u5DE6\u4FA7 FDL \u7F16\u8F91\u5668\u4E2D\u52A0\u8F7D NCD\uFF08\u6216 CAF\uFF09\u3002", "\uC67C\uCABD FDL \uD3B8\uC9D1\uAE30\uC5D0\uC11C NCD(\uB610\uB294 CAF)\uB97C \uC5EC\uC138\uC694."));
    var show = new Sw.JComboBox(Java.to([tr("Compatible", null, "\uD638\uD658\uB418\uB294 \uAC83"), tr("All for this CAFD", null, "\uC774 CAFD \uC804\uCCB4")], "java.lang.Object[]"));
    var sheetBox = new Sw.JComboBox();
    var search = new Sw.JTextField();
    var refresh = new Sw.JButton(tr("Refresh", "\u5237\u65B0", "\uC0C8\uB85C \uACE0\uCE68"));
    head.add(info, gbc(0, 0, 1, 4));
    head.add(new Sw.JLabel(tr("Show:", "\u663E\u793A\uFF1A", "\uD45C\uC2DC:")), gbc(0, 1, 0));
    head.add(show, gbc(1, 1, 0));
    head.add(new Sw.JLabel(tr("Sheet:", "\u901F\u67E5\u8868\uFF1A", "\uCE58\uD2B8\uC2DC\uD2B8:")), gbc(2, 1, 0));
    head.add(sheetBox, gbc(3, 1, 1));
    head.add(new Sw.JLabel(tr("Search:", "\u641C\u7D22\uFF1A", "\uAC80\uC0C9:")), gbc(0, 2, 0));
    head.add(search, gbc(1, 2, 1, 2));
    head.add(refresh, gbc(3, 2, 0));
    p.add(head, Awt.BorderLayout.NORTH);

    var state = { ix: null, tree: null, codes: [], view: [], sel: null };
    var codeCols = ["Status", "Description", "Sheet"];
    var codeColsKo = ["\uC0C1\uD0DC", "\uC124\uBA85", "\uCE58\uD2B8\uC2DC\uD2B8"];
    var codeModel = new Sw.table.AbstractTableModel({
      getRowCount: function () { return state.view.length; },
      getColumnCount: function () { return 3; },
      getColumnName: function (c) { return tr(codeCols[c], null, codeColsKo[c]); },
      getValueAt: function (r, c) {
        var x = state.view[r];
        return c === 0 ? stText(x.status) : c === 1 ? x.code.desc : x.code.sheet;
      }
    });
    var stepCols = ["Status", "Group", "Function", "Byte / mask", "Current", "Target", "Sheet comment"];
    var stepColsKo = ["\uC0C1\uD0DC", "\uADF8\uB8F9", "\uD568\uC218", "\uBC14\uC774\uD2B8 / \uB9C8\uC2A4\uD06C", "\uD604\uC7AC \uAC12", "\uBAA9\uD45C \uAC12", "\uCE58\uD2B8\uC2DC\uD2B8 \uBA54\uBAA8"];
    var stepModel = new Sw.table.AbstractTableModel({
      getRowCount: function () { return state.sel ? state.sel.results.length : 0; },
      getColumnCount: function () { return stepCols.length; },
      getColumnName: function (c) { return tr(stepCols[c], null, stepColsKo[c]); },
      getValueAt: function (r, c) {
        var x = state.sel.results[r], s = x.step;
        switch (c) {
          case 0: return stText(x.status);
          case 1: return s.addr + (x.hit && x.hit.group ? "  " + x.hit.group : "");
          case 2: return x.fname || "-";
          case 3: return s.start + (s.end > s.start ? "-" + s.end : "") + "  " + s.mask;
          case 4: return x.current;
          case 5: return x.target;
          default: return s.comment;
        }
      }
    });
    function statusRenderer(getStatus) {
      var base = new Sw.table.DefaultTableCellRenderer();
      return new Sw.table.TableCellRenderer({
        getTableCellRendererComponent: function (t, v, sel, foc, row, col) {
          var c = base.getTableCellRendererComponent(t, v, sel, foc, row, col);
          if (!sel) c.setForeground(col === 0 ? STATUS[getStatus(row)].color : t.getForeground());
          return c;
        }
      });
    }
    var codeTable = new Sw.JTable(codeModel);
    codeTable.setDefaultRenderer(java.lang.Object.class, statusRenderer(function (r) { return state.view[r].status; }));
    codeTable.setSelectionMode(Sw.ListSelectionModel.SINGLE_SELECTION);
    codeTable.getColumnModel().getColumn(0).setPreferredWidth(130);
    codeTable.getColumnModel().getColumn(1).setPreferredWidth(330);
    codeTable.getColumnModel().getColumn(2).setPreferredWidth(110);
    var stepTable = new Sw.JTable(stepModel);
    stepTable.setDefaultRenderer(java.lang.Object.class, statusRenderer(function (r) { return state.sel.results[r].status; }));
    stepTable.setSelectionMode(Sw.ListSelectionModel.SINGLE_SELECTION);
    var detail = new Sw.JLabel(" ");
    var bGo = new Sw.JButton(tr("Go to", "\u8F6C\u5230", "\uC774\uB3D9")), bApply = new Sw.JButton(tr("Apply", "\u5E94\u7528", "\uC801\uC6A9")), status = new Sw.JLabel(" ");
    var bXml = new Sw.JButton(tr("Copy XML", null, "XML \uBCF5\uC0AC"));
    var bXmlGroup = new Sw.JButton(tr("Copy with group", null, "\uADF8\uB8F9 \uD3EC\uD568 \uBCF5\uC0AC"));
    bGo.setToolTipText(tr("Select this function in the FDL tree (the selected step, or the first one)", null, "FDL \uD2B8\uB9AC\uC5D0\uC11C \uC774 \uD568\uC218\uB97C \uC120\uD0DD\uD569\uB2C8\uB2E4(\uC120\uD0DD\uD55C \uB2E8\uACC4 \uB610\uB294 \uCCAB \uB2E8\uACC4)"));
    bApply.setToolTipText(tr("Pick these values in the FDL editor (only the open NCD changes; save and code in E-Sys as usual)", null, "FDL \uD3B8\uC9D1\uAE30\uC5D0\uC11C \uC774 \uAC12\uB4E4\uC744 \uC120\uD0DD\uD569\uB2C8\uB2E4(\uC5F4\uB9B0 NCD\uB9CC \uBC14\uB01C; \uC800\uC7A5\uACFC \uCF54\uB529\uC740 \uD3C9\uC18C\uCC98\uB7FC E-Sys\uC5D0\uC11C)"));
    bXml.setToolTipText(tr("Copy the cheat-key XML of the function selected in the FDL editor tree (or the selected cheat-sheet step)", null, "FDL \uD3B8\uC9D1\uAE30 \uD2B8\uB9AC\uC5D0\uC11C \uC120\uD0DD\uD55C \uD568\uC218(\uC5C6\uC73C\uBA74 \uC120\uD0DD\uD55C \uCE58\uD2B8\uC2DC\uD2B8 \uB2E8\uACC4)\uC758 \uCE58\uD2B8\uD0A4 XML\uC744 \uD074\uB9BD\uBCF4\uB4DC\uC5D0 \uBCF5\uC0AC\uD569\uB2C8\uB2E4"));
    bXmlGroup.setToolTipText(tr("Copy the same XML wrapped in <group id=\"...\">", null, "\uAC19\uC740 XML\uC744 <group id=\"...\">\uB85C \uAC10\uC2F8\uC11C \uBCF5\uC0AC\uD569\uB2C8\uB2E4"));
    if (h.applyEnabled === false) {                 // untested E-Sys version without "Try anyway"
      bApply.setEnabled(false);
      bApply.setToolTipText(h.applyOffReason || tr("Apply is off on this E-Sys version", null, "\uC774 E-Sys \uBC84\uC804\uC5D0\uC11C\uB294 \uC801\uC6A9\uC774 \uAEBC\uC838 \uC788\uC2B5\uB2C8\uB2E4"));
    }
    var actions = new Sw.JPanel(new Awt.FlowLayout(Awt.FlowLayout.RIGHT, 4, 0));
    actions.add(bGo); actions.add(bApply); actions.add(bXml); actions.add(bXmlGroup);
    var stepHead = new Sw.JPanel(new Awt.BorderLayout(4, 2));
    stepHead.add(detail, Awt.BorderLayout.CENTER);
    stepHead.add(actions, Awt.BorderLayout.EAST);
    stepHead.add(status, Awt.BorderLayout.SOUTH);
    var stepPanel = new Sw.JPanel(new Awt.BorderLayout());
    stepPanel.add(stepHead, Awt.BorderLayout.NORTH);
    stepPanel.add(new Sw.JScrollPane(stepTable), Awt.BorderLayout.CENTER);
    var vsplit = new Sw.JSplitPane(Sw.JSplitPane.VERTICAL_SPLIT, new Sw.JScrollPane(codeTable), stepPanel);
    vsplit.setResizeWeight(0.6);
    p.add(vsplit, Awt.BorderLayout.CENTER);


    function filterView() {
      var mode = show.getSelectedIndex(), sh = sheetBox.getSelectedItem(), q = String(search.getText() || "").toLowerCase();
      state.view = state.codes.filter(function (x) {
        if (mode === 0 && x.status === "bad") return false;
        if (sh && String(sh) !== ALL_SHEETS && x.code.sheet !== String(sh)) return false;
        if (q && (x.code.desc + " " + x.code.sheet + " " + x.results.map(function (r) { return r.fname + " " + r.step.comment; }).join(" ")).toLowerCase().indexOf(q) < 0) return false;
        return true;
      });
      codeModel.fireTableDataChanged();
      state.sel = null; stepModel.fireTableDataChanged(); detail.setText(" ");
    }
    var ALL_SHEETS = tr("All sheets", null, "\uBAA8\uB4E0 \uCE58\uD2B8\uC2DC\uD2B8");
    function recheck(keepSel) {
      if (!state.ix) return;
      var oldDesc = keepSel && state.sel ? state.sel.code : null;
      state.ix = indexCaf(state.tree);
      state.codes = (sheetsByCafd[state.ix.cid] || []).map(function (code) { return checkCode(state.ix, code); });
      var order = { ok: 0, custom: 1, partial: 2, set: 3, bad: 4 };
      state.codes.sort(function (a, b) { return (order[a.status] - order[b.status]) || (a.code.desc < b.code.desc ? -1 : 1); });
      var n = state.codes.filter(function (x) { return x.status !== "bad"; }).length;
      info.setText("<html><b>" + state.ix.ecu + "  CAFD_" + state.ix.cid + "_" + state.ix.ver + "</b>: " +
                   tf(tr("{total} cheat sheet entries, {n} fit this version", null, "\uCE58\uD2B8\uC2DC\uD2B8 \uD56D\uBAA9 {total}\uAC1C, \uC774 \uBC84\uC804\uC5D0 \uB9DE\uB294 \uAC83 {n}\uAC1C"),
                      ["total", state.codes.length, "n", n]) + "</html>");
      var sheets = [ALL_SHEETS];
      state.codes.forEach(function (x) { if (sheets.indexOf(x.code.sheet) < 0) sheets.push(x.code.sheet); });
      var cur = sheetBox.getSelectedItem();
      sheetBox.setModel(new Sw.DefaultComboBoxModel(Java.to(sheets, "java.lang.Object[]")));
      if (cur && sheets.indexOf(String(cur)) >= 0) sheetBox.setSelectedItem(cur);
      filterView();
      if (oldDesc) for (var i = 0; i < state.view.length; i++) if (state.view[i].code === oldDesc) { codeTable.setRowSelectionInterval(i, i); break; }
    }
    function load(tree) {
      state.tree = tree;
      status.setText(" ");
      state.ix = tree ? indexCaf(tree) : null;
      if (!state.ix) { info.setText(tr("Load an NCD (or CAF) in the FDL editor on the left.", "\u8BF7\u5728\u5DE6\u4FA7 FDL \u7F16\u8F91\u5668\u4E2D\u52A0\u8F7D NCD\uFF08\u6216 CAF\uFF09\u3002", "\uC67C\uCABD FDL \uD3B8\uC9D1\uAE30\uC5D0\uC11C NCD(\uB610\uB294 CAF)\uB97C \uC5EC\uC138\uC694.")); state.codes = []; filterView(); return; }
      if (sheetsByCafd === null) loadSheets();
      recheck(false);
    }
    codeTable.getSelectionModel().addListSelectionListener(function (e) {
      if (e.getValueIsAdjusting()) return;
      var i = codeTable.getSelectedRow();
      state.sel = i >= 0 ? state.view[i] : null;
      stepModel.fireTableDataChanged();
      detail.setText(state.sel ? "<html><b>" + state.sel.code.desc + "</b>  (" + state.sel.code.sheet + ", " + kindText(state.sel.code.kind) + ")</html>" : " ");
    });
    show.addActionListener(function () { filterView(); });
    sheetBox.addActionListener(function () { filterView(); });
    search.addActionListener(function () { filterView(); });
    refresh.addActionListener(function () { if (sheetsByCafd !== null) loadSheets(); ui.reload(); });
    bGo.addActionListener(function () {
      if (!state.sel) { status.setText(tr("Pick an entry first.", null, "\uBA3C\uC800 \uD56D\uBAA9\uC744 \uC120\uD0DD\uD558\uC138\uC694.")); return; }
      var i = Math.max(0, stepTable.getSelectedRow()), r = state.sel.results[i];
      if (!r || !r.hit) { status.setText(tr("That function isn't in this CAFD version.", null, "\uADF8 \uD568\uC218\uAC00 \uC774 CAFD \uBC84\uC804\uC5D0 \uC5C6\uC2B5\uB2C8\uB2E4.")); return; }
      goTo(state.tree, r.hit.node);
      status.setText(" ");
    });
    function copyXml(withGroup) {
      var tree = split ? findTree(split.getLeftComponent()) : null;
      var info = selectedFunction(tree) || selectedStepInfo(state, stepTable.getSelectedRow());
      if (!info) {
        status.setText(tr("Select a function in the FDL editor tree or a cheat-sheet step first.", null, "FDL \uD3B8\uC9D1\uAE30 \uD2B8\uB9AC\uC5D0\uC11C \uD568\uC218\uB97C \uC120\uD0DD\uD558\uAC70\uB098 \uCE58\uD2B8\uC2DC\uD2B8 \uD56D\uBAA9\uC744 \uBA3C\uC800 \uC120\uD0DD\uD558\uC138\uC694."));
        return;
      }
      var text = cheatXml(info, withGroup);
      try {
        copyToClipboard(text);
        log("Cheat Sheet: copied XML " + text.replace(/\r\n/g, " "));
        status.setText(tf(tr(withGroup ? "Copied XML with its group: {xml}" : "Copied XML to the clipboard: {xml}", null,
                             withGroup ? "\uADF8\uB8F9 \uD3EC\uD568 XML\uC744 \uD074\uB9BD\uBCF4\uB4DC\uC5D0 \uBCF5\uC0AC\uD588\uC2B5\uB2C8\uB2E4: {xml}"
                                        : "XML\uC744 \uD074\uB9BD\uBCF4\uB4DC\uC5D0 \uBCF5\uC0AC\uD588\uC2B5\uB2C8\uB2E4: {xml}"),
                          ["xml", text.replace(/\r\n/g, " ")]));
      } catch (eC) {
        log("Cheat Sheet: XML copy failed: " + eC);
        status.setText(tf(tr("XML copy failed: {error}", null, "XML \uBCF5\uC0AC \uC2E4\uD328: {error}"), ["error", eC]));
      }
    }
    bXml.addActionListener(function () { copyXml(false); });
    bXmlGroup.addActionListener(function () { copyXml(true); });
    bApply.addActionListener(function () {
      if (!state.sel) { status.setText(tr("Pick an entry first.", null, "\uBA3C\uC800 \uD56D\uBAA9\uC744 \uC120\uD0DD\uD558\uC138\uC694.")); return; }
      var done = 0, skipped = [], errs = [];
      state.sel.results.forEach(function (r) {
        if (r.status === "ok" || r.status === "custom") {
          try { if (r.status === "ok") applyStep(state.tree, r); else applyCustom(state.tree, r); done++; }
          catch (e) { errs.push(r.fname + ": " + e); }
        } else if (r.status !== "set") skipped.push((r.fname || r.step.addr + "/" + r.step.start) + " (" + stText(r.status) + ")");
      });
      log("Cheat Sheet: applied '" + state.sel.code.desc + "' (" + state.sel.code.sheet + "): " + done + " value(s)" +
          (skipped.length ? ", skipped " + skipped.join(", ") : "") + (errs.length ? ", errors " + errs.join("; ") : ""));
      recheck(true);
      status.setText(tf(tr("{done} value(s) set in the FDL editor", null, "FDL \uD3B8\uC9D1\uAE30\uC5D0\uC11C \uAC12 {done}\uAC1C\uB97C \uC124\uC815\uD588\uC2B5\uB2C8\uB2E4"), ["done", done]) +
                     (skipped.length ? tf(tr(", {n} skipped", null, ", {n}\uAC1C \uAC74\uB108\uB700"), ["n", skipped.length]) : "") +
                     (errs.length ? ", " + errs.join("; ") : "") +
                     (done ? tr(". Save and code in E-Sys as usual.", null, ". \uC800\uC7A5\uACFC \uCF54\uB529\uC740 \uD3C9\uC18C\uCC98\uB7FC E-Sys\uC5D0\uC11C \uD558\uC138\uC694.") : ""));
    });
    return { panel: p, load: load, recheck: recheck, state: state };
  }

  // ------------------------------------------------------------------ window = FDL Editor + pane
  var split = null, lastCaf = null;

  function open() {
    var ctlClass = h.cls("com.bmw.esys.gui.control.EsysController");     // EsysGUIController on E-Sys 26.04
    var ctl = Java.type(ctlClass.getName());                             // static openModule(...) below
    var inst = h.field(null, ctlClass, "instance").get(null);
    var frame = h.esysFrame();
    var curField = h.field(null, h.cls("com.bmw.esys.gui.control.EsysFrame"), "currentView");
    // Is E-Sys's FDL editor view (or our split around it) what's on screen? E-Sys's "current module" isn't enough: one
    // of our tool views (FA Helper, DTC, ...) can be showing while E-Sys still has FDLEditor as its module.
    var fdl = null;
    try { var mc = inst.getCachedModules().get("FDLEditor"); fdl = mc ? mc.getView() : null; } catch (eM) {}
    var shown = curField.get(frame);
    if (shown !== split && (!fdl || shown !== fdl)) {
      if (fdl && String(inst.getCurrentModule()) === "FDLEditor") {
        // E-Sys is still in its FDL Editor, only covered by one of our views: put its view back as it is (re-opening
        // the module would exit it first and could drop the NCD that's open in it)
        Java.type("com.bmw.esys.gui.AbstractView").replace(shown, fdl);
        curField.set(frame, fdl);
        fdl.setVisible(true);
      } else {
        ctl.openModule("FDLEditor", "module.section.editors", new java.util.HashMap());   // E-Sys's own FDL Editor module
      }
    }
    var view = curField.get(frame);
    if (!ui) {
      var pane = buildPane();
      ui = { pane: pane, reload: function () { lastCaf = null; } };
    }
    if (!split) {
      split = new Sw.JSplitPane(Sw.JSplitPane.HORIZONTAL_SPLIT);
      split.setResizeWeight(0.6);
      split.setRightComponent(ui.pane.panel);
      split.putClientProperty("ocmCheatSheet", java.lang.Boolean.TRUE);
    }
    if (view !== split) {
      // a Cheat Sheet split from an earlier agent instance (hot reload) is unwrapped: keep only E-Sys's FDL view
      var inner = (view instanceof Sw.JSplitPane && view.getClientProperty("ocmCheatSheet")) ? view.getLeftComponent() : view;
      Java.type("com.bmw.esys.gui.AbstractView").replace(view, split);
      split.setLeftComponent(inner);
      inner.setVisible(true);
      curField.set(frame, split);
      split.setDividerLocation(0.6);
    }
    split.setVisible(true);   // E-Sys hides the view it switches away from (EsysFrame.setCurrentViewVisible)
    h.selectOurBar();
    lastCaf = null;
    var w = Sw.SwingUtilities.getWindowAncestor(split);
    if (w) { w.validate(); w.repaint(); }
  }

  // While the window is showing: follow what the FDL editor has open. A newly opened CAFD is checked one tick later (after
  // the agent has labelled it, so value names like "aktiv" resolve) and once more ~5 s later (labels from a definition
  // that was built on demand).
  var pending = null, recheckAt = 0, ticks = 0;
  function tick() {
    ticks++;
    if (!split || !split.isShowing() || !ui) return;
    var tree = findTree(split.getLeftComponent());
    var caf = tree ? uoOf(tree.getModel().getRoot()) : null;
    if (caf !== lastCaf) {
      if (pending !== caf) { pending = caf; return; }
      lastCaf = caf; pending = null; recheckAt = ticks + 5;
      try { ui.pane.load(tree); } catch (e) { log("Cheat Sheet: " + e); }
      return;
    }
    if (recheckAt && ticks >= recheckAt) {
      recheckAt = 0;
      try { ui.pane.recheck(true); } catch (e2) {}
    }
  }

  return { open: open, tick: tick, view: function () { return split; },   // view: for the section's selection mark
           // for tests (esys/test_apply.js): Apply's own steps on whatever CAFD the FDL editor shows
           test: { findTree: findTree, indexCaf: indexCaf, applyStep: applyStep, applyCustom: applyCustom,
                   fdlController: fdlController, tvalueHex: tvalueHex,
                   xmlEscape: xmlEscape, stripStorageTag: stripStorageTag, xmlComment: xmlComment, xmlValue: xmlValue,
                   functionXml: functionXml, cheatXml: cheatXml, selectedFunction: selectedFunction,
                   selectedStepInfo: selectedStepInfo, copyToClipboard: copyToClipboard } };
});
