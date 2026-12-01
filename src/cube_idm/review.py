from __future__ import annotations

import html
import json
import os
from pathlib import Path

from .schema import Event, Session, read_json, read_jsonl

_HTML = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cube-IDM review · __SESSION_ID__</title>
<style>
:root{color-scheme:dark;font:14px/1.45 system-ui,sans-serif;background:#101316;color:#e7ecef}
body{margin:0;display:grid;grid-template-columns:minmax(0,1.4fr) minmax(320px,.6fr);height:100vh}
main{padding:16px;min-width:0;display:flex;flex-direction:column;gap:12px}
aside{padding:16px;border-left:1px solid #29323a;overflow:auto}
video{width:100%;max-height:60vh;background:#000;border-radius:8px}
h1{font-size:16px;margin:0 0 6px}h2{font-size:13px;margin:14px 0 6px;color:#8fa1ad}
.meta{color:#8fa1ad;font-size:12px}.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
button{background:#22303a;color:#e7ecef;border:1px solid #344651;border-radius:6px;padding:6px 10px;cursor:pointer}
button:hover{background:#2b3d49}button.primary{background:#1d5f4a;border-color:#2d8f70}
input,select{background:#182127;color:#e7ecef;border:1px solid #344651;border-radius:5px;padding:5px}
input[type=number]{width:88px}
table{border-collapse:collapse;width:100%;font-size:12px}
th,td{padding:5px 6px;border-bottom:1px solid #222b32;text-align:left;white-space:nowrap}
tr.event{cursor:pointer}tr.event:hover{background:#1a242c}tr.selected{background:#203a35}
.ok{color:#79d7a5}.warn{color:#f0c674}.bad{color:#ee8a8a}.muted{color:#7d8f9b}
#timeline{position:relative;height:64px;background:#161e24;border:1px solid #29323a;border-radius:8px;overflow:hidden}
.tick{position:absolute;top:0;bottom:0;width:2px;background:#79d7a5;opacity:.8}
.tick.rotation{background:#f0c674}.tick.regrip{background:#7d8f9b}
.tlabel{position:absolute;top:8px;font-size:10px;transform:translateX(-50%);color:#cfe0e8}
.hint{font-size:12px;color:#7d8f9b}
</style>
<body>
<main>
  <div>
    <h1>Cube-IDM review</h1>
    <div class="meta" id="meta"></div>
  </div>
  <video id="video" controls preload="metadata"></video>
  <div id="timeline" title="Click to seek"></div>
  <div class="row">
    <button id="play">Play/Pause (Space)</button>
    <button id="back">← 1 frame</button>
    <button id="forward">→ 1 frame</button>
    <button id="add">Add event at playhead</button>
    <button class="primary" id="download">Download reviewed JSONL</button>
  </div>
  <div class="hint">Click a row or timeline tick to seek. Edit the selected event on the right. <b>A</b> accepts, <b>D</b> deletes, <b>J</b>/<b>K</b> moves between events.</div>
</main>
<aside>
  <h2>Selected event</h2>
  <div id="editor" class="muted">Select an event.</div>
  <h2>Events</h2>
  <table><thead><tr><th>#</th><th>t</th><th>type</th><th>move</th><th>src</th><th>status</th></tr></thead><tbody id="rows"></tbody></table>
</aside>
<script>
const session=__SESSION__;
const events=__EVENTS__;
const video=document.getElementById('video');
const rows=document.getElementById('rows');
const editor=document.getElementById('editor');
const timeline=document.getElementById('timeline');
let selected=-1;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function anchor(e){return Number.isFinite(Number(e.anchor_t))?Number(e.anchor_t):(Number(e.t_start)+Number(e.t_end))/2}
function setStatus(e,status){e.review_status=status}
function renderMeta(){
  const m=session.capture||{};
  document.getElementById('meta').textContent=[session.session_id,session.video_id,m.deviceName,m.hardwareName,`${events.length} events`].filter(Boolean).join(' · ');
}
function renderTimeline(){
  const duration=Number.isFinite(video.duration)&&video.duration>0?video.duration:Math.max(1,...events.map(e=>Number(e.t_end)||0));
  timeline.innerHTML='';
  for(const [index,event] of events.entries()){
    const tick=document.createElement('div');
    tick.className='tick '+(event.type||'');
    tick.style.left=(anchor(event)/duration*100)+'%';
    tick.title=`${index} ${event.move||event.type} @ ${anchor(event).toFixed(2)}s`;
    tick.onclick=event.stopPropagation;
    timeline.appendChild(tick);
    if(event.move){
      const label=document.createElement('span');
      label.className='tlabel';
      label.textContent=event.move;
      label.style.left=(anchor(event)/duration*100)+'%';
      timeline.appendChild(label);
    }
  }
  timeline.onclick=event=>{
    const rect=timeline.getBoundingClientRect();
    video.currentTime=Math.max(0,Math.min(duration,(event.clientX-rect.left)/rect.width*duration));
    video.play().catch(()=>{});
  };
}
function renderRows(){
  rows.innerHTML='';
  for(const [index,event] of events.entries()){
    const tr=document.createElement('tr');
    tr.className='event'+(index===selected?' selected':'');
    tr.innerHTML=`<td>${index}</td><td>${anchor(event).toFixed(3)}</td><td>${esc(event.type)}</td><td>${esc(event.move||'')}</td><td>${esc(event.source)}</td><td class="${event.review_status==='accepted'?'ok':event.review_status==='rejected'?'bad':''}">${esc(event.review_status||'')}</td>`;
    tr.onclick=()=>{selected=index;seek(anchor(event));renderRows();renderEditor();};
    rows.appendChild(tr);
  }
}
function renderEditor(){
  if(selected<0||selected>=events.length){editor.innerHTML='<span class="muted">Select an event.</span>';return;}
  const e=events[selected];
  editor.innerHTML=`
    <div class="row"><label>type <select id="f-type">${['face','wide','slice','rotation','regrip','unknown'].map(t=>`<option ${t===e.type?'selected':''}>${t}</option>`).join('')}</select></label>
    <label>move <input id="f-move" value="${esc(e.move||'')}" size="8"></label></div>
    <div class="row"><label>start <input id="f-start" type="number" step="0.001" value="${Number(e.t_start).toFixed(3)}"></label>
    <label>end <input id="f-end" type="number" step="0.001" value="${Number(e.t_end).toFixed(3)}"></label></div>
    <div class="row"><label>confidence <input id="f-conf" type="number" min="0" max="1" step="0.01" value="${Number(e.confidence).toFixed(2)}"></label>
    <button id="f-save">Apply</button><button id="f-accept">Accept</button><button id="f-reject">Reject</button><button id="f-delete">Delete</button></div>
    <div class="meta">source=${esc(e.source)} anchor=${anchor(e).toFixed(3)}s</div>`;
  document.getElementById('f-save').onclick=()=>{
    e.type=document.getElementById('f-type').value;
    e.move=document.getElementById('f-move').value.trim()||null;
    e.t_start=Math.max(0,Number(document.getElementById('f-start').value));
    e.t_end=Math.max(e.t_start,Number(document.getElementById('f-end').value));
    e.confidence=Math.max(0,Math.min(1,Number(document.getElementById('f-conf').value)));
    e.anchor_t=(e.t_start+e.t_end)/2;
    renderTimeline();renderRows();renderEditor();
  };
  document.getElementById('f-accept').onclick=()=>{setStatus(e,'accepted');renderRows();renderEditor();};
  document.getElementById('f-reject').onclick=()=>{setStatus(e,'rejected');renderRows();renderEditor();};
  document.getElementById('f-delete').onclick=()=>{if(!confirm('Delete this event?'))return;events.splice(selected,1);selected=Math.min(selected,events.length-1);renderTimeline();renderRows();renderEditor();};
}
function seek(t){video.currentTime=Math.max(0,Math.min(Number.isFinite(video.duration)?video.duration:1e9,Number(t)||0));}
function step(delta){video.pause();seek((video.currentTime||0)+delta);}
function moveSelection(delta){
  if(!events.length)return;
  selected=Math.max(0,Math.min(events.length-1,(selected<0?0:selected)+delta));
  seek(anchor(events[selected]));renderRows();renderEditor();
}
document.getElementById('play').onclick=()=>video.paused?video.play().catch(()=>{}):video.pause();
document.getElementById('back').onclick=()=>step(-1/(session.fps||30));
document.getElementById('forward').onclick=()=>step(1/(session.fps||30));
document.getElementById('add').onclick=()=>{
  const t=video.currentTime||0;
  const event={video_id:session.video_id,type:'face',source:'manual',confidence:1,t_start:t,t_end:t+0.1,anchor_t:t+0.05,move:null,axis:null,layers:null,amount:null,review_status:'accepted',timing:'manual'};
  events.push(event);events.sort((a,b)=>anchor(a)-anchor(b));selected=events.indexOf(event);
  renderTimeline();renderRows();renderEditor();
};
document.getElementById('download').onclick=()=>{
  const lines=events.map(e=>JSON.stringify(e)).join('\n')+'\n';
  const url=URL.createObjectURL(new Blob([lines],{type:'application/x-ndjson'}));
  const link=document.createElement('a');link.href=url;link.download=(session.session_id||'events')+'.reviewed.jsonl';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
};
document.addEventListener('keydown',event=>{
  if(event.target instanceof HTMLInputElement||event.target instanceof HTMLSelectElement)return;
  if(event.code==='Space'){event.preventDefault();document.getElementById('play').click();}
  else if(event.key==='ArrowLeft'){event.preventDefault();step(-1/(session.fps||30));}
  else if(event.key==='ArrowRight'){event.preventDefault();step(1/(session.fps||30));}
  else if(event.key.toLowerCase()==='a'&&selected>=0){setStatus(events[selected],'accepted');renderRows();renderEditor();}
  else if(event.key.toLowerCase()==='d'&&selected>=0){events.splice(selected,1);selected=Math.min(selected,events.length-1);renderTimeline();renderRows();renderEditor();}
  else if(event.key.toLowerCase()==='j'){moveSelection(-1);}
  else if(event.key.toLowerCase()==='k'){moveSelection(1);}
});
video.addEventListener('loadedmetadata',renderTimeline);
renderMeta();renderTimeline();renderRows();renderEditor();
</script>
</html>
"""


def _json_for_script(value) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def build_review_html(
    session_dir: str | Path,
    *,
    video_path: str | Path | None = None,
    events_path: str | Path | None = None,
    out_path: str | Path | None = None,
) -> Path:
    session_dir = Path(session_dir)
    dataset_root = session_dir.parent.parent
    session_data = read_json(session_dir / "session.json")
    session = Session.from_dict(session_data)
    events_file = (
        Path(events_path)
        if events_path
        else dataset_root / "annotations" / session.session_id / "events.jsonl"
    )
    events = read_jsonl(events_file)
    target = Path(out_path) if out_path else events_file.parent / "review.html"
    video = Path(video_path) if video_path else Path(session.video)
    if not video.is_absolute():
        video = (dataset_root / video).resolve()
    try:
        relative_video = Path(os.path.relpath(video.resolve(), target.parent.resolve())).as_posix()
    except ValueError:
        relative_video = video.resolve().as_posix()

    payload = [_event_for_review(event) for event in events]
    document = _HTML.replace("__SESSION_ID__", html.escape(session.session_id))
    document = document.replace("__SESSION__", _json_for_script(session.to_dict()))
    document = document.replace("__EVENTS__", _json_for_script(payload))
    video_tag = (
        '<video id="video" controls preload="metadata" '
        f'src="{html.escape(relative_video, quote=True)}"></video>'
    )
    document = document.replace('<video id="video" controls preload="metadata"></video>', video_tag)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8")
    return target


def _event_for_review(event: Event) -> dict:
    data = event.to_dict()
    data["anchor_t"] = event.anchor_t
    return data

