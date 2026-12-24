// Node checks for the v2.1 E-Sys scripts (no E-Sys / Nashorn needed): the Storage Info comment tag in
// esys/agent.js and the cheat-key XML builder + clipboard copy in esys/cheatsheet.js.
//   node tests/v21_js_check.js [build root]
// Prints one V21_JS_CHECKS line; exits 1 when a check fails.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = process.argv[2] ? path.resolve(process.argv[2]) : path.join(__dirname, "..");
let pass = 0;
const failures = [];
function eq(actual, expected, name) {
  if (actual === expected) pass++;
  else failures.push(name + "\n    got:  " + JSON.stringify(actual) + "\n    want: " + JSON.stringify(expected));
}
function ok(value, name) { eq(!!value, true, name); }

// ---------------------------------------------------------------- esys/agent.js
const agentSrc = fs.readFileSync(path.join(ROOT, "esys", "agent.js"), "utf8");
const storageBlock = /\/\/ <storage-info>([\s\S]*?)\/\/ <\/storage-info>/.exec(agentSrc);
if (!storageBlock) {
  failures.push("agent.js: <storage-info> block not found");
} else {
  const actx = {};
  vm.createContext(actx);
  vm.runInContext(storageBlock[1], actx);
  const tag = actx.storageInfoTag, add = actx.addStorageInfo;
  const ntag = actx.storageNameTag, nadd = actx.addStorageNameTag;

  eq(tag("3000", 2, 2, "00000010b"), "[group=3000, start=2, end=2, mask=00000010b]", "storageInfoTag format");
  eq(tag("300B", 8, 9, "11111111b"), "[group=300B, start=8, end=9, mask=11111111b]", "storageInfoTag multi byte");

  function fakeFn(comment, name) {
    let c = comment, n = name;
    return {
      getComment: () => c,
      setComment: (v) => { c = v; },
      comment: () => c,
      getName: () => n,
      setName: (v) => { n = v; },
      name: () => n
    };
  }

  let fn = fakeFn(null);
  eq(add(fn, "3000", 2, 2, "00000010b"), true, "add: empty comment -> added");
  eq(fn.comment(), "[group=3000, start=2, end=2, mask=00000010b]", "add: empty comment -> tag only");

  fn = fakeFn("BMW note");
  eq(add(fn, "3000", 2, 2, "00000010b"), true, "add: keeps comment -> added");
  eq(fn.comment(), "BMW note | [group=3000, start=2, end=2, mask=00000010b]", "add: existing comment preserved");

  eq(add(fn, "3000", 2, 2, "00000010b"), false, "duplicate tag -> not added again");
  eq(fn.comment(), "BMW note | [group=3000, start=2, end=2, mask=00000010b]", "duplicate: comment unchanged");

  const spaced = fakeFn("BMW note | [group=3000,  start=2,end=2,  mask=00000010b]");
  eq(add(spaced, "3000", 2, 2, "00000010b"), false, "duplicate with other spacing -> not added");
  eq(spaced.comment(), "BMW note | [group=3000,  start=2,end=2,  mask=00000010b]", "duplicate spacing: unchanged");

  const other = fakeFn("BMW note | [group=3000, start=2, end=2, mask=00000010b]");
  eq(add(other, "3000", 3, 3, "00000010b"), true, "different byte -> another tag is added");
  ok(other.comment().indexOf("start=3, end=3") > 0, "different byte: second tag present");

  // v2.1.1: the tree-visible function name tag
  eq(ntag("3503", 2, 2, "00000010b"), " [3503 | 2-2 | 00000010b]", "storageNameTag single byte format");
  eq(ntag("300B", 8, 9, "11111111b"), " [300B | 8-9 | 11111111b]", "storageNameTag multi byte format");

  fn = fakeFn(null, "SCD_DELAY_COUNT_HW (?)");
  eq(nadd(fn, "3503", 2, 2, "00000010b"), "SCD_DELAY_COUNT_HW (?)", "addName: returns the clean name");
  eq(fn.name(), "SCD_DELAY_COUNT_HW (?) [3503 | 2-2 | 00000010b]", "addName: tag appended to the function name");
  eq(nadd(fn, "3503", 2, 2, "00000010b"), "SCD_DELAY_COUNT_HW (?)", "addName duplicate: clean name still returned");
  eq(fn.name(), "SCD_DELAY_COUNT_HW (?) [3503 | 2-2 | 00000010b]", "addName duplicate: never added twice");

  fn = fakeFn(null, "INBAND_RINGING");
  eq(nadd(fn, "300B", 8, 9, "11111111b"), "INBAND_RINGING", "addName multi byte: clean name");
  eq(fn.name(), "INBAND_RINGING [300B | 8-9 | 11111111b]", "addName multi byte: name with tag");

  fn = fakeFn(null, "OLD_NAME [3503 | 3-3 | 00000010b]");
  eq(nadd(fn, "3503", 2, 2, "00000010b"), "OLD_NAME", "addName stale tag: stripped from the clean name");
  eq(fn.name(), "OLD_NAME [3503 | 2-2 | 00000010b]", "addName stale tag: refreshed, not stacked");

  fn = fakeFn(null, "X [ 3503|2-2|00000010b ]");
  eq(nadd(fn, "3503", 2, 2, "00000010b"), "X", "addName spaced tag: recognized and normalized");
  eq(fn.name(), "X [3503 | 2-2 | 00000010b]", "addName spaced tag: one normal tag");

  fn = fakeFn(null, null);
  eq(nadd(fn, "3503", 2, 2, "00000010b"), "", "addName empty name: clean name empty");
  eq(fn.name(), "[3503 | 2-2 | 00000010b]", "addName empty name: no leading space");

  // the original agent dump / matching logic stays untouched
  ok(agentSrc.indexOf("addStorageInfo(fn, addr, start, end, maskStr);") > 0, "agent: comment tag call site");
  ok(agentSrc.indexOf("cleanFnName = addStorageNameTag(fn, addr, start, end, maskStr);") > 0, "agent: name tag call site");
  const callAt = agentSrc.indexOf("cleanFnName = addStorageNameTag(fn, addr, start, end, maskStr);");
  const dumpAt = agentSrc.indexOf("xmlEscape(cleanFnName)");
  ok(callAt > 0 && dumpAt > callAt, "agent: tag added before the dump <Function> line");
  ok(agentSrc.indexOf("<Function name=\"' + xmlEscape(cleanFnName)") > 0, "agent: dump <Function> uses the clean name");
  ok(agentSrc.indexOf("xmlEscape(fn.getName())") < 0, "agent: no dump of the tagged fn.getName()");
  // every fn.getName() comparison runs before the tag is added
  const lastCmpAt = agentSrc.lastIndexOf("isPlaceholder(fn.getName())");
  ok(lastCmpAt > 0 && lastCmpAt < callAt, "agent: name comparisons end before the name tag is added");
  ok(agentSrc.indexOf("var uKey = start + \"|\" + end + \"|\" + normMask(maskStr);") > 0, "agent: uKey matching untouched");
  ok(agentSrc.indexOf("System.getProperty(\"ocm.showStorageInfo\", \"1\")") > 0, "agent: ocm.showStorageInfo property");

  const escBlock = /  function xmlEscape\(s\) \{[\s\S]*?\n  \}/.exec(agentSrc);
  if (!escBlock) failures.push("agent.js: xmlEscape not found");
  else {
    const ectx = {};
    vm.createContext(ectx);
    vm.runInContext(escBlock[0], ectx);
    eq(ectx.xmlEscape('a&b<c>d"e'), "a&amp;b&lt;c&gt;d&quot;e", "agent xmlEscape &, <, >, \"");
    eq(ectx.xmlEscape(null), "", "agent xmlEscape null");
  }
}

// ---------------------------------------------------------------- esys/cheatsheet.js
const csSrc = fs.readFileSync(path.join(ROOT, "esys", "cheatsheet.js"), "utf8");
let clip = null;
const logs = [];
function Color(r, g, b) { this.r = r; this.g = g; this.b = b; }
function StringSelection(text) { this.text = text; }
const ctx = {
  java: {
    io: { File: function File() {} },
    util: { Arrays: {} },
    awt: {
      Color: Color,
      Toolkit: {
        getDefaultToolkit: () => ({
          getSystemClipboard: () => ({ setContents: (sel) => { clip = sel.text; } })
        })
      },
      datatransfer: {}
    }
  },
  javax: { swing: {}, xml: { parsers: {} } },
  Java: {
    to: (x) => x,
    type: (name) => {
      if (name === "java.awt.datatransfer.StringSelection") return StringSelection;
      throw new Error("Java.type: unexpected " + name);
    }
  }
};
vm.createContext(ctx);
let factory = null;
try {
  factory = vm.runInContext(csSrc, ctx);
} catch (e) {
  failures.push("cheatsheet.js: load failed: " + e);
}
if (typeof factory !== "function") {
  failures.push("cheatsheet.js: did not return the factory function");
} else {
  const cs = factory({
    tr: (en, zh, ko) => (ko !== undefined ? ko : en),
    log: (m) => { logs.push(String(m)); }
  });
  const T = cs.test;

  // tvalue stub: hex string -> getUnitVal() list of byte arrays
  function tval(hex) {
    const bytes = [];
    for (let i = 0; i + 1 < hex.length; i += 2) bytes.push(parseInt(hex.substr(i, 2), 16));
    const units = bytes.map((b) => ({ getValue: () => [b] }));
    return { getUnitVal: () => ({ size: () => units.length, get: (i) => units[i] }) };
  }
  function list(arr) { return { size: () => arr.length, get: (i) => arr[i] }; }
  function cp(hex, name) { return { getValues: () => tval(hex), getParamName: () => name }; }
  function fnObj(o) {
    return {
      getName: () => o.name,
      getComment: () => o.comment,
      getInterpretation: () => (o.cur === null ? null : { getValues: () => tval(o.cur) }),
      getCondParam: () => list((o.cps || []).map((c) => cp(c[0], c[1]))),
      getStorageInfo: () => ({
        getStart: () => ({ intValue: () => o.start }),
        getEnd: () => ({ intValue: () => o.end }),
        getMask: () => ({ getValue: () => o.mask })
      })
    };
  }
  function node(obj) {
    return {
      getUserObjectNoWrapper: () => { throw new Error("no wrapper"); },
      getUserObject: () => obj
    };
  }
  function treeWith(pathObjs) {
    const comps = pathObjs.map(node);
    const path = { getPathCount: () => comps.length, getPathComponent: (i) => comps[i] };
    return { getSelectionPath: () => path };
  }

  // xmlEscape
  eq(T.xmlEscape('a&b<c>d"e'), "a&amp;b&lt;c&gt;d&quot;e", "cheatsheet xmlEscape &, <, >, \"");
  eq(T.xmlEscape(undefined), "", "cheatsheet xmlEscape undefined");
  eq(T.xmlEscape(7), "7", "cheatsheet xmlEscape number");

  // Storage Info tag stripping (the exact tag agent.js appends)
  const agentTag = "[group=3000, start=2, end=2, mask=00000010b]";
  const nameTag = "[3503 | 2-2 | 00000010b]";
  eq(T.stripStorageTag("BMW note | " + agentTag), "BMW note", "stripStorageTag: after note");
  eq(T.stripStorageTag(agentTag), "", "stripStorageTag: tag only");
  eq(T.stripStorageTag("plain note"), "plain note", "stripStorageTag: plain note kept");
  eq(T.stripStorageTag(null), "", "stripStorageTag: null");
  // v2.1.1 name tag (E-Sys 25.10.03 FDL tree shows fn.getName() only)
  eq(T.stripStorageTag("SCD_DELAY_COUNT_HW (?) " + nameTag), "SCD_DELAY_COUNT_HW (?)", "stripStorageTag: name tag");
  eq(T.stripStorageTag("INBAND_RINGING [300B | 8-9 | 11111111b]"), "INBAND_RINGING", "stripStorageTag: multi byte name tag");
  eq(T.stripStorageTag("NAME " + nameTag + " | BMW note"), "NAME | BMW note",
     "stripStorageTag: name tag with a following comment");
  eq(T.stripStorageTag(nameTag), "", "stripStorageTag: name tag only");
  eq(T.stripStorageTag("wert_01 [default]"), "wert_01 [default]", "stripStorageTag: other brackets kept");

  // comment = name + description
  eq(T.xmlComment("INBAND_RINGING", "BMW note | " + agentTag), "INBAND_RINGING - BMW note", "xmlComment: name - desc, tag removed");
  eq(T.xmlComment("SCD_DELAY_COUNT_HW (?) " + nameTag, agentTag), "SCD_DELAY_COUNT_HW (?)",
     "xmlComment: name tag stripped and comment was only the comment tag");
  eq(T.xmlComment("SCD_DELAY_COUNT_HW (?) " + nameTag, "BMW note | " + agentTag), "SCD_DELAY_COUNT_HW (?) - BMW note",
     "xmlComment: tagged name + note, both tags removed");
  eq(T.xmlComment("AMBIENTE_RGB " + nameTag, null), "AMBIENTE_RGB", "xmlComment: tagged name only");
  eq(T.xmlComment("NAME", "NAME"), "NAME", "xmlComment: same name and comment");
  eq(T.xmlComment("NAME", null), "NAME", "xmlComment: name only");
  eq(T.xmlComment("", "desc"), "desc", "xmlComment: desc only");
  eq(T.xmlComment("NAME", "line1\r\nline2"), "NAME - line1 line2", "xmlComment: newlines collapsed");
  eq(T.xmlComment("NAME", "NAME - already prefixed"), "NAME - already prefixed", "xmlComment: no double prefix");

  // value: name when unique, else hex
  eq(T.xmlValue(fnObj({ name: "F", cur: "01", cps: [["00", "wert_01 nicht_aktiv"], ["01", "wert_02 aktiv"]] })),
     "aktiv", "xmlValue: single byte value name");
  eq(T.xmlValue(fnObj({ name: "F", cur: "00", cps: [["00", "wert_01 nicht_aktiv [default]"], ["01", "wert_02 aktiv"]] })),
     "nicht_aktiv", "xmlValue: strips wert_xx and [default]");
  eq(T.xmlValue(fnObj({ name: "F", cur: "01", cps: [["01", "wert_01 aktiv"], ["01", "wert_02 ein"]] })),
     "01", "xmlValue: ambiguous names -> hex");
  eq(T.xmlValue(fnObj({ name: "F", cur: "01", cps: [] })), "01", "xmlValue: no values -> hex");
  eq(T.xmlValue(fnObj({ name: "F", cur: "0A", cps: [["0A", "wert_01 0A"]] })), "0A", "xmlValue: hex-looking name -> hex");
  eq(T.xmlValue(fnObj({ name: "F", cur: "045244", cps: [["045244", "Lmm1"]] })), "04, 52, 44", "xmlValue: multi byte hex list");
  eq(T.xmlValue(fnObj({ name: "F", cur: null, cps: [] })), "", "xmlValue: no value");
  eq(T.xmlValue(fnObj({ name: "F", cur: "01", cps: [["01", "wert_01"]] })), "wert_01", "xmlValue: plain wert name");

  // function / group XML
  const info = { addr: "3000", start: 2, end: 2, mask: "00000010b", comment: 'A & "B" <x>', value: "01" };
  eq(T.functionXml(info),
     '<function start="2" end="2" mask="00000010b" comment="A &amp; &quot;B&quot; &lt;x&gt;">01</function>',
     "functionXml: escaped comment, attributes and value");
  eq(T.cheatXml(info, false),
     '<function start="2" end="2" mask="00000010b" comment="A &amp; &quot;B&quot; &lt;x&gt;">01</function>',
     "cheatXml: single function");
  eq(T.cheatXml({ addr: "3000", start: 26, end: 26, mask: "00000010b", comment: "Launch Control", value: "01" }, true),
     '<group id="3000">\r\n  <function start="26" end="26" mask="00000010b" comment="Launch Control">01</function>\r\n</group>',
     "cheatXml: with group (CRLF)");
  eq(T.cheatXml({ addr: "300B", start: 8, end: 9, mask: "11111111b", comment: "", value: "04, 52" }, true),
     '<group id="300B">\r\n  <function start="8" end="9" mask="11111111b" comment="">04, 52</function>\r\n</group>',
     "cheatXml: multi byte, empty comment");
  eq(T.functionXml({ start: 0, end: 0, mask: "00000011b", comment: "x", value: "Ein" }),
     '<function start="0" end="0" mask="00000011b" comment="x">Ein</function>', "functionXml: value name");

  // selected function from the FDL editor tree (v2.1.1: the tree name itself carries the tag)
  const fobj = fnObj({ name: "AMBIENTE_RGB " + nameTag, comment: "BMW note | " + agentTag, start: 2, end: 2, mask: "00000010b",
                       cur: "01", cps: [["00", "wert_01 nicht_aktiv"], ["01", "wert_02 aktiv"]] });
  const groupObj = { getAddress: () => "3000", getName: () => "Ambient" };
  const cafObj = { getAddress: undefined };
  const tree = treeWith([cafObj, { }, groupObj, fobj]);
  const sel = T.selectedFunction(tree);
  ok(sel && sel.addr === "3000" && sel.start === 2 && sel.end === 2 && sel.mask === "00000010b",
     "selectedFunction: group/start/end/mask from the tree path");
  eq(sel.comment, "AMBIENTE_RGB - BMW note", "selectedFunction: comment without Storage Info tag");
  eq(sel.value, "aktiv", "selectedFunction: current value");
  eq(T.cheatXml(sel, true),
     '<group id="3000">\r\n  <function start="2" end="2" mask="00000010b" comment="AMBIENTE_RGB - BMW note">aktiv</function>\r\n</group>',
     "selectedFunction -> group XML");

  // a value node under the function selects that function too
  const valueTree = treeWith([cafObj, { }, groupObj, fobj, { getFormat: () => null }]);
  ok(T.selectedFunction(valueTree) && T.selectedFunction(valueTree).start === 2, "selectedFunction: value node climbs to function");

  // group row / empty selection -> null
  eq(T.selectedFunction(treeWith([cafObj, { }, groupObj])), null, "selectedFunction: group only -> null");
  eq(T.selectedFunction({ getSelectionPath: () => null }), null, "selectedFunction: no selection -> null");
  eq(T.selectedFunction(null), null, "selectedFunction: no tree -> null");

  // cheat-sheet step fallback
  const step = { addr: "3000", start: 26, end: 26, mask: "00000010b", value: "01", comment: "sheet comment" };
  let state = { sel: { results: [{ step: step, hit: { addr: "3000", fn: fobj } }] } };
  let stepInfo = T.selectedStepInfo(state, 0);
  eq(stepInfo.addr, "3000", "selectedStepInfo: hit addr");
  eq(stepInfo.comment, "AMBIENTE_RGB - BMW note", "selectedStepInfo: hit comment without tag");
  eq(stepInfo.value, "aktiv", "selectedStepInfo: current value from the open CAFD");
  eq(T.selectedStepInfo(state, -1).start, 26, "selectedStepInfo: no row -> first step");

  state = { sel: { results: [{ step: step, hit: null }] } };
  stepInfo = T.selectedStepInfo(state, 0);
  eq(stepInfo.comment, "sheet comment", "selectedStepInfo: no hit -> step comment");
  eq(stepInfo.value, "01", "selectedStepInfo: no hit -> step value");
  eq(T.selectedStepInfo(null, 0), null, "selectedStepInfo: nothing selected -> null");

  // clipboard copy through java.awt.Toolkit
  T.copyToClipboard('<function start="2" end="2" mask="00000010b" comment="X">01</function>');
  eq(clip, '<function start="2" end="2" mask="00000010b" comment="X">01</function>', "copyToClipboard: text reached the clipboard");

  // the buttons and their handlers are wired in buildPane
  ok(csSrc.indexOf("bXml.addActionListener(function () { copyXml(false); });") > 0, "cheatsheet: Copy XML button handler");
  ok(csSrc.indexOf("bXmlGroup.addActionListener(function () { copyXml(true); });") > 0, "cheatsheet: Copy with group button handler");
  ok(csSrc.indexOf("actions.add(bXml); actions.add(bXmlGroup);") > 0, "cheatsheet: buttons in the action bar");
  ok(csSrc.indexOf('tr("Copy XML", null, "XML \\uBCF5\\uC0AC")') > 0, "cheatsheet: Korean label XML copy");
  ok(csSrc.indexOf('tr("Copy with group", null, "\\uADF8\\uB8F9 \\uD3EC\\uD568 \\uBCF5\\uC0AC")') > 0, "cheatsheet: Korean label group copy");
  ok(csSrc.indexOf("Java.type(\"java.awt.datatransfer.StringSelection\")") > 0, "cheatsheet: standard StringSelection");
  ok(csSrc.indexOf("getSystemClipboard().setContents") > 0, "cheatsheet: system clipboard");
}

console.log("V21_JS_CHECKS passed=" + pass + " failed=" + failures.length);
if (failures.length) {
  console.log(failures.map((f) => "FAIL " + f).join("\n"));
  process.exit(1);
}
