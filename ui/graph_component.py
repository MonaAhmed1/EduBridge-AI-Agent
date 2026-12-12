"""Self-contained interactive knowledge graph (SVG + vanilla JS, no CDN).

Layout: radial tree - root in the centre, one ring per BFS level.  Click a
node to highlight its relations and read its summary and evidence.  Edges
that no document excerpt supports are dashed and labelled "inferred".
All text is inserted with ``textContent`` (never innerHTML) so document
content cannot inject markup.
"""
from __future__ import annotations

import json

_TEMPLATE = r"""
<div id="eb-wrap" style="display:flex;gap:14px;font-family:Inter,system-ui,sans-serif;color:#0F172A;flex-wrap:wrap">
  <div style="flex:1 1 520px;min-width:300px;background:#fff;border:1px solid #E2E8F0;border-radius:16px;
              box-shadow:0 1px 2px rgba(15,23,42,.06)">
    <svg id="eb-svg" viewBox="0 0 900 580" width="100%" style="display:block"></svg>
  </div>
  <div id="eb-panel" style="flex:0 1 270px;min-width:230px;background:#fff;border:1px solid #E2E8F0;
       border-radius:16px;padding:14px 16px;box-shadow:0 1px 2px rgba(15,23,42,.06);max-height:560px;overflow:auto;font-size:13px"></div>
</div>
<script>
const DATA = __DATA__;
const NS = "http://www.w3.org/2000/svg";
const svg = document.getElementById("eb-svg"), panel = document.getElementById("eb-panel");
const COLORS = ["#4F46E5","#7C3AED","#0EA5E9","#14B8A6","#F59E0B","#EC4899"];
const W = 900, H = 580, CX = W/2, CY = H/2;
const byId = {}; DATA.nodes.forEach(n => byId[n.id] = n);
const adj = {}; DATA.nodes.forEach(n => adj[n.id] = []);
DATA.edges.forEach(e => { adj[e.source].push(e.target); adj[e.target].push(e.source); });

// BFS spanning tree for the layout
const parent = {}, kids = {}; DATA.nodes.forEach(n => kids[n.id] = []);
const seen = new Set([DATA.root]), queue = [DATA.root];
while (queue.length) { const cur = queue.shift();
  adj[cur].forEach(nx => { if (!seen.has(nx)) { seen.add(nx); parent[nx] = cur; kids[cur].push(nx); queue.push(nx); } }); }
const leaves = id => kids[id].length ? kids[id].reduce((s,k) => s + leaves(k), 0) : 1;
const maxLevel = Math.max(1, ...DATA.nodes.map(n => n.level));
const rx = (W/2 - 90) / maxLevel, ry = (H/2 - 60) / maxLevel;
const pos = {}; pos[DATA.root] = {x: CX, y: CY};
function place(id, a0, a1) {
  const total = leaves(id); let a = a0;
  kids[id].forEach(k => { const span = (a1 - a0) * leaves(k) / total, mid = a + span/2;
    const lv = byId[k].level; pos[k] = {x: CX + rx*lv*Math.cos(mid), y: CY + ry*lv*Math.sin(mid)};
    place(k, a, a + span); a += span; });
}
place(DATA.root, -Math.PI/2, 3*Math.PI/2);
const orphans = DATA.nodes.filter(n => !seen.has(n.id));
orphans.forEach((n, i) => { const a = 2*Math.PI*i/orphans.length - Math.PI/2, lv = maxLevel;
  pos[n.id] = {x: CX + rx*lv*Math.cos(a), y: CY + ry*lv*Math.sin(a)}; });

function el(tag, attrs, parentEl) { const e = document.createElementNS(NS, tag);
  Object.entries(attrs || {}).forEach(([k,v]) => e.setAttribute(k, v)); (parentEl || svg).appendChild(e); return e; }
const defs = el("defs"); const mk = el("marker", {id:"arr", viewBox:"0 0 10 10", refX:"9", refY:"5", markerWidth:"6", markerHeight:"6", orient:"auto-start-reverse"}, defs);
el("path", {d:"M0 0L10 5L0 10z", fill:"#94A3B8"}, mk);

const edgeEls = DATA.edges.map(e => { const a = pos[e.source], b = pos[e.target];
  const dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1, r = 24;
  const line = el("line", {x1: a.x + dx/len*r, y1: a.y + dy/len*r, x2: b.x - dx/len*(r+4), y2: b.y - dy/len*(r+4),
    stroke: e.supported ? "#94A3B8" : "#D97706", "stroke-width": e.supported ? 1.8 : 1.6,
    "stroke-dasharray": e.supported ? "" : "5 4", "marker-end": "url(#arr)"});
  const t = el("title", {}, line); t.textContent = e.relation + (e.supported ? "" : " (inferred - not stated in your documents)");
  return {e, line}; });

function labelLines(text) { const w = text.split(" "); if (text.length <= 14 || w.length < 2) return [text];
  const mid = Math.ceil(w.length/2); return [w.slice(0, mid).join(" "), w.slice(mid).join(" ")]; }

const nodeEls = DATA.nodes.map(n => { const p = pos[n.id], g = el("g", {style:"cursor:pointer"});
  const r = n.id === DATA.root ? 26 : 20;
  el("circle", {cx:p.x, cy:p.y, r:r, fill: n.connected ? COLORS[n.level % COLORS.length] : "#94A3B8",
                stroke:"#fff", "stroke-width":3}, g);
  const txt = el("text", {x:p.x, y:p.y + r + 14, "text-anchor":"middle", "font-size":12, "font-weight":600, fill:"#0F172A",
                          "paint-order":"stroke", stroke:"#fff", "stroke-width":3}, g);
  labelLines(n.label).forEach((line, i) => { const ts = el("tspan", {x:p.x, dy: i ? 13 : 0}, txt); ts.textContent = line; });
  const tip = el("title", {}, g); tip.textContent = n.summary || n.label;
  g.addEventListener("click", () => select(n.id)); return {n, g}; });

function add(tag, text, style) { const e = document.createElement(tag); e.textContent = text; if (style) e.style.cssText = style; panel.appendChild(e); return e; }
function select(id) {
  const n = byId[id], nb = new Set([id]);
  DATA.edges.forEach(e => { if (e.source === id || e.target === id) { nb.add(e.source); nb.add(e.target); } });
  nodeEls.forEach(o => o.g.style.opacity = nb.has(o.n.id) ? 1 : 0.25);
  edgeEls.forEach(o => o.line.style.opacity = (o.e.source === id || o.e.target === id) ? 1 : 0.15);
  panel.textContent = "";
  add("div", n.label, "font-size:16px;font-weight:700;margin-bottom:4px");
  add("div", n.summary || "No summary available.", "color:#475569;margin-bottom:10px");
  if (n.evidence.length) add("div", "Evidence: " + n.evidence.map(r => "[" + r + "]").join(" "), "color:#4F46E5;font-weight:600;margin-bottom:10px");
  else add("div", "No direct evidence excerpt for this node.", "color:#B45309;margin-bottom:10px");
  add("div", "Relationships", "font-weight:700;margin-bottom:4px");
  let any = false;
  DATA.edges.forEach(e => { if (e.source !== id && e.target !== id) return; any = true;
    const out = e.source === id, other = byId[out ? e.target : e.source];
    const line = (out ? "→ " : "← ") + (e.relation || "related to") + " " + other.label + (e.supported ? "" : "  (inferred)");
    add("div", line, "padding:4px 0;border-bottom:1px solid #F1F5F9;color:" + (e.supported ? "#0F172A" : "#B45309")); });
  if (!any) add("div", "No relationships.", "color:#64748B");
  const btn = add("button", "Reset view", "margin-top:12px;padding:6px 10px;border:1px solid #CBD5E1;border-radius:8px;background:#fff;cursor:pointer");
  btn.addEventListener("click", reset);
}
function reset() { nodeEls.forEach(o => o.g.style.opacity = 1); edgeEls.forEach(o => o.line.style.opacity = 1);
  panel.textContent = ""; add("div", DATA.topic, "font-size:16px;font-weight:700;margin-bottom:6px");
  add("div", "Click a node to see its summary, evidence and relationships.", "color:#475569;margin-bottom:10px");
  add("div", "Solid grey arrow = relationship stated in your documents.", "color:#475569;margin-bottom:4px");
  add("div", "Dashed amber arrow = inferred, not stated in your documents.", "color:#B45309"); }
reset();
</script>
"""


def build_graph_html(knowledge_map: dict) -> str:
    """Return the HTML for ``streamlit.components.v1.html``."""
    payload = {
        "topic": knowledge_map["topic"], "root": knowledge_map["root"],
        "nodes": knowledge_map["nodes"], "edges": knowledge_map["edges"],
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return _TEMPLATE.replace("__DATA__", data)
