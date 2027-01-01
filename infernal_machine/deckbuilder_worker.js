// The deck builder's Python in the browser (docs/deck-builder.md, "On the web"): Pyodide runs the engine and `deckbuilder_web.answer`
// here, off the page's thread, so the page never freezes. The site build (tools/build_site.py) puts engine.zip and cards.json beside
// this file.
//
// Protocol: the page posts {id, method, path, query, body}; this answers {id, status, body}. While starting, it posts {stage: text},
// then {ready: true} or {fatal: message}. Requests that arrive before it is ready wait, and are answered in order.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";  // a module worker: the page starts it with {type: "module"}

let call = null;

async function fetched(name, as) {
  const response = await fetch(name);
  if (!response.ok) throw new Error(`Couldn't download ${name} (${response.status})`);
  return as === "text" ? response.text() : response.arrayBuffer();
}

async function start() {
  postMessage({stage: "Downloading Python"});
  const py = await loadPyodide();
  postMessage({stage: "Loading the engine"});
  py.unpackArchive(await fetched("engine.zip", "bytes"), "zip", {extractDir: "/engine"});
  postMessage({stage: "Downloading cards"});
  py.globals.set("cards_json", await fetched("cards.json", "text"));
  postMessage({stage: "Reading cards"});
  py.runPython(`
import sys
sys.path.insert(0, "/engine")
from infernal_machine.deckbuilder_web import answer_json, browser_session
session = browser_session(cards_json)
del cards_json
def call(request):
    return answer_json(session, request)
`);
  call = py.globals.get("call");
  const status = JSON.parse(call(JSON.stringify({method: "GET", path: "/status", query: {}, body: {}}))).body;
  if (status.error) throw new Error(status.error);
}

const ready = start().then(() => postMessage({ready: true}), (err) => { postMessage({fatal: String(err.message || err)}); throw err; });

onmessage = async (event) => {
  const {id, method, path, query, body} = event.data;
  try {
    await ready;
    postMessage({id, ...JSON.parse(call(JSON.stringify({method, path, query, body})))});
  } catch (err) {
    postMessage({id, status: 500, body: {error: String(err.message || err)}});
  }
};
