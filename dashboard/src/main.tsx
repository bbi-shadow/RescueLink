import React, {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import './style.css';

type Status = 'NEW'|'VERIFIED'|'ASSIGNED'|'RESOLVED';
type TriageResult = {model_version:string;suggested_priority:number;text_priority:number;class_scores?:Record<string,number>|null;reasons:string[];confidence?:number|null;confidence_kind?:string|null;low_confidence?:boolean;requires_review?:boolean};
type TriageInfo = {available:boolean;model_version:string;algorithm:string;training_source:string|null;dataset_sha256:string|null;feature_count:number;review_threshold:number|null;samples:{train:number;validation:number;test:number}|null;test_metrics:{macro_f1:number;p1_precision:number;p1_recall:number;baseline_macro_f1:number;baseline_p1_recall:number}|null};
type Incident = {message_id:string; incident_id:string; version:number; effective_priority:number; status:Status; assigned_team:string|null; received_at_ms:number;
  body:{text:string;priority:number;latitude:number|null;longitude:number|null;accuracy_m:number|null;location_captured_at_ms:number|null;location_text:string;created_at_ms:number;expires_at_ms:number;people_count:number;needs:string[];sender_account_id?:string|null};
  ai:TriageResult};
const statuses:Record<Status,string>={NEW:'Chờ xác minh',VERIFIED:'Đã xác minh',ASSIGNED:'Đã phân công',RESOLVED:'Đã hoàn tất'};
const needNames:Record<string,string>={medical:'Y tế',evacuation:'Sơ tán',food:'Thực phẩm',water:'Nước uống',other:'Khác'};
const date=(ms:number)=>new Date(ms).toLocaleString('vi-VN');
function ClassScores({scores}:{scores?:Record<string,number>|null}){
  if(!scores)return <p className="score-unavailable">Không có điểm từng lớp khi đang dùng baseline từ khóa.</p>;
  return <div className="class-scores" aria-label="Điểm phân loại theo lớp">{[1,2,3].map(p=>{const value=scores[`P${p}`]??0;return <div className={`score-row p${p}`} key={p}><b>P{p}</b><progress max={1} value={value}/><span>{(value*100).toFixed(1)}%</span></div>})}</div>;
}

function MapPanel({items,onSelect}:{items:Incident[];onSelect:(id:string)=>void}){
  const container=useRef<HTMLDivElement>(null);
  const map=useRef<maplibregl.Map|null>(null);
  const markers=useRef<maplibregl.Marker[]>([]);
  const [heat,setHeat]=useState(false);
  const [tiles,setTiles]=useState(false);
  const [mapError,setMapError]=useState('');
  useEffect(()=>{
    if(!container.current)return;
    try {
      const m=new maplibregl.Map({container:container.current,center:[108.2,16.07],zoom:10,
        style:{version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#e2ebe7'}}]}});
      m.on('load',()=>{m.addSource('sos-heat',{type:'geojson',data:{type:'FeatureCollection',features:[]}});m.addLayer({id:'sos-heat',type:'heatmap',source:'sos-heat',layout:{visibility:'none'},paint:{'heatmap-weight':['get','weight'],'heatmap-radius':35,'heatmap-opacity':.65}});});
      m.addControl(new maplibregl.NavigationControl(),'top-right');
      m.on('error',()=>setMapError('Không tải được một phần bản đồ. Danh sách SOS vẫn hoạt động.'));
      map.current=m;
    }catch{setMapError('Thiết bị không hỗ trợ WebGL. Xem tọa độ trong chi tiết SOS.');}
    return ()=>{map.current?.remove();map.current=null;};
  },[]);
  useEffect(()=>{
    if(!map.current)return;
    markers.current.forEach(m=>m.remove());
    markers.current=[];
    items.filter(i=>i.body.latitude!==null&&i.body.longitude!==null).forEach(i=>{
      const el=document.createElement('button');
      el.className=`map-pin p${i.effective_priority}`;
      el.textContent=`P${i.effective_priority}`;el.title=i.body.location_text;
      el.onclick=()=>onSelect(i.message_id);
      markers.current.push(new maplibregl.Marker({element:el}).setLngLat([i.body.longitude!,i.body.latitude!]).addTo(map.current!));
    });
  },[items,onSelect]);
  useEffect(()=>{if(heat&&map.current?.getSource('sos-heat')){const source=map.current.getSource('sos-heat') as maplibregl.GeoJSONSource;source.setData({type:'FeatureCollection',features:items.filter(i=>i.status!=='RESOLVED'&&i.body.latitude!==null&&i.body.longitude!==null).map(i=>({type:'Feature',properties:{weight:4-i.effective_priority},geometry:{type:'Point',coordinates:[i.body.longitude!,i.body.latitude!]}}))});}},[items,heat]);
  function toggleHeat(){
    const m=map.current;if(!m?.getSource('sos-heat'))return;
    const source=m.getSource('sos-heat') as maplibregl.GeoJSONSource;
    source.setData({type:'FeatureCollection',features:items.filter(i=>i.status!=='RESOLVED'&&i.body.longitude!==null&&i.body.latitude!==null).map(i=>({type:'Feature',properties:{weight:4-i.effective_priority},geometry:{type:'Point',coordinates:[i.body.longitude!,i.body.latitude!]}}))});
    m.setLayoutProperty('sos-heat','visibility',heat?'none':'visible');setHeat(!heat);
  }
  function enableTiles(){
    const m=map.current;if(!m)return;
    if(!m.isStyleLoaded()){setMapError('Bản đồ đang khởi tạo, thử lại sau một giây.');return;}
    if(!m.getSource('osm')){
      m.addSource('osm',{type:'raster',tiles:['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],tileSize:256,attribution:'© OpenStreetMap contributors'});
      m.addLayer({id:'osm',type:'raster',source:'osm'},'sos-heat');
    }
    setTiles(true);
  }
  function fit(){
    const located=items.filter(i=>i.body.latitude!==null&&i.body.longitude!==null);
    if(!located.length||!map.current)return;
    const bounds=new maplibregl.LngLatBounds();
    located.forEach(i=>bounds.extend([i.body.longitude!,i.body.latitude!]));
    map.current.fitBounds(bounds,{padding:80,maxZoom:14});
  }
  return <section className="map-panel"><div ref={container} className="map"/><div className="map-tools">
    {!tiles&&<button onClick={enableTiles}>Bật nền OSM trực tuyến</button>}<button onClick={fit}>Xem tất cả điểm</button><button onClick={toggleHeat}>{heat?'Ẩn heatmap':'Xem heatmap'}</button>
  </div><div className="map-caption">{mapError||'Bản đồ tọa độ • Nền OSM tùy chọn cần Internet; nhà cung cấp tile nhận vùng bản đồ đang xem.'}</div></section>;
}

function App(){
  const [token,setToken]=useState(()=>sessionStorage.getItem('rescuelink_token')||'');
  const [authUser,setAuthUser]=useState(()=>sessionStorage.getItem('rescuelink_user')||'');
  const [authRole,setAuthRole]=useState(()=>sessionStorage.getItem('rescuelink_role')||'');
  const [inputToken,setInputToken]=useState('');
  const [authMode,setAuthMode]=useState<'login'|'bootstrap'>('login');
  const [authUsername,setAuthUsername]=useState('');
  const [authPassword,setAuthPassword]=useState('');
  const [authError,setAuthError]=useState('');
  const [authBusy,setAuthBusy]=useState(false);
  const [newUsername,setNewUsername]=useState('');
  const [newPassword,setNewPassword]=useState('');
  const [newRole,setNewRole]=useState<'operator'|'admin'>('operator');
  const [accountMessage,setAccountMessage]=useState('');
  const [items,setItems]=useState<Incident[]>([]);
  const [total,setTotal]=useState(0);
  const [offset,setOffset]=useState(0);
  const [selected,setSelected]=useState<string|null>(null);
  const [error,setError]=useState('');
  const [actionError,setActionError]=useState('');
  const [notice,setNotice]=useState('');
  const [previewBusy,setPreviewBusy]=useState(false);
  const [timelineError,setTimelineError]=useState('');
  const [timelineLoading,setTimelineLoading]=useState(false);
  const [search,setSearch]=useState('');
  const [query,setQuery]=useState('');
  const [filter,setFilter]=useState('ALL');
  const scope=useRef({token,offset,query,filter});scope.current={token,offset,query,filter};
  const refreshSequence=useRef(0);
  const [lastRefresh,setLastRefresh]=useState<number|null>(null);
  const [team,setTeam]=useState('');
  const [saving,setSaving]=useState(false);
  const [priority,setPriority]=useState(2);
  const [reason,setReason]=useState('');
  const [previewText,setPreviewText]=useState('');
  const [preview,setPreview]=useState<TriageResult|null>(null);
  const [triageInfo,setTriageInfo]=useState<TriageInfo|null>(null);
  const [triageInfoError,setTriageInfoError]=useState('');
  const [stats,setStats]=useState<{total:number;statuses:Record<string,number>;open_priorities:Record<string,number>}|null>(null);
  const [timeline,setTimeline]=useState<{event:string;details:string;at_ms:number}[]>([]);
  async function api(path:string,init:RequestInit={}){
    const r=await fetch('/api'+path,{...init,headers:{'Authorization':`Bearer ${token}`,'Content-Type':'application/json',...init.headers}});
    if(r.status===401){logout();throw new Error('Phiên đã hết hạn hoặc không còn hợp lệ. Hãy đăng nhập lại.');}
    if(!r.ok){let message=`HTTP ${r.status}`;try{const j=await r.json();message=typeof j.detail==='string'?j.detail:message;}catch{}throw new Error(message);}
    return r.json();
  }
  async function authenticate(event:React.FormEvent){
    event.preventDefault();setAuthError('');setAuthBusy(true);
    try{
      let result:any;
      if(authMode==='bootstrap'){
        const response=await fetch('/api/v1/auth/bootstrap',{method:'POST',headers:{'Authorization':`Bearer ${inputToken.trim()}`,'Content-Type':'application/json'},body:JSON.stringify({username:authUsername,password:authPassword})});
        result=await response.json();if(!response.ok)throw new Error(result.detail||`HTTP ${response.status}`);
      }else{
        const response=await fetch('/api/v1/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:authUsername,password:authPassword})});
        result=await response.json();if(!response.ok)throw new Error(result.detail||`HTTP ${response.status}`);
      }
      sessionStorage.setItem('rescuelink_token',result.access_token);sessionStorage.setItem('rescuelink_user',result.username);sessionStorage.setItem('rescuelink_role',result.role);
      setToken(result.access_token);setAuthUser(result.username);setAuthRole(result.role);setAuthPassword('');setInputToken('');
    }catch(e){setAuthError((e as Error).message);}finally{setAuthBusy(false);}
  }
  async function createAccount(event:React.FormEvent){
    event.preventDefault();setAccountMessage('');
    try{await api('/v1/auth/operators',{method:'POST',body:JSON.stringify({username:newUsername,password:newPassword,role:newRole})});setNewUsername('');setNewPassword('');setAccountMessage('Đã tạo tài khoản. Gửi mật khẩu cho người dùng qua kênh riêng.');}
    catch(e){setAccountMessage(`Không tạo được: ${(e as Error).message}`);}
  }
  async function refresh(){
    const sequence=++refreshSequence.current;
    const isCurrent=()=>scope.current.token===token&&scope.current.offset===offset&&scope.current.query===query&&scope.current.filter===filter&&sequence===refreshSequence.current;
    const params=new URLSearchParams({limit:'100',offset:String(offset)});
    if(query)params.set('q',query);
    if(filter!=='ALL')params.set('status',filter);
    try{const [j,st]=await Promise.all([api(`/v1/sos?${params.toString()}`),api('/v1/stats')]);
      if(!isCurrent())return false;
      setStats(st);setItems(j.items);setTotal(j.total);setLastRefresh(Date.now());setError('');return true;
    }catch(e){if(isCurrent())setError((e as Error).message);return false;}
  }
  useEffect(()=>{const timer=setTimeout(()=>{setQuery(search.trim());setOffset(0);},300);return()=>clearTimeout(timer);},[search]);
  useEffect(()=>{if(!token)return;void refresh();const timer=setInterval(refresh,5000);return()=>clearInterval(timer);},[token,offset,query,filter]);
  useEffect(()=>{if(!token){setTriageInfo(null);return;}let cancelled=false;void api('/v1/triage/info').then(data=>{if(!cancelled){setTriageInfo(data);setTriageInfoError('');}}).catch(e=>{if(!cancelled)setTriageInfoError((e as Error).message);});return()=>{cancelled=true;};},[token]);
  const current=items.find(i=>i.message_id===selected);
  useEffect(()=>{
    let cancelled=false;
    setTeam(current?.assigned_team||'');setPriority(current?.effective_priority||2);setReason('');setTimeline([]);setTimelineError('');
    setTimelineLoading(!!selected&&!!token);
    if(selected&&token)void api(`/v1/sos/${selected}/events`).then(data=>{if(!cancelled)setTimeline(data);}).catch(e=>{if(!cancelled)setTimelineError((e as Error).message);}).finally(()=>{if(!cancelled)setTimelineLoading(false);});
    return()=>{cancelled=true;};
  },[selected,current?.version,token]);
  function beginAction(){setActionError('');setNotice('');}
  function logout(){
    scope.current={token:'',offset:0,query:'',filter:'ALL'};++refreshSequence.current;
    sessionStorage.removeItem('rescuelink_token');sessionStorage.removeItem('rescuelink_user');sessionStorage.removeItem('rescuelink_role');setToken('');setAuthUser('');setAuthRole('');setInputToken('');setItems([]);setStats(null);setTotal(0);setOffset(0);setSelected(null);setLastRefresh(null);setError('');setActionError('');setNotice('');setPreview(null);setPreviewText('');setSearch('');setFilter('ALL');
  }
  function auditDetails(details:string){
    try{const d=JSON.parse(details);return [d.team&&`Đội: ${d.team}`,d.reason&&`P${d.from} → P${d.to}: ${d.reason}`].filter(Boolean).join(' · ');}catch{return details;}
  }
  const filtered=items;
  function changeFilter(value:string){setSelected(null);setOffset(0);setFilter(value);}
  function changeSearch(value:string){setSelected(null);setOffset(0);setSearch(value);}
  async function advance(){
    if(!current)return;
    const next:Partial<Record<Status,Status>>={NEW:'VERIFIED',VERIFIED:'ASSIGNED',ASSIGNED:'RESOLVED'};
    beginAction();setSaving(true);
    try{await api(`/v1/sos/${current.message_id}`,{method:'PATCH',body:JSON.stringify({version:current.version,status:next[current.status],assigned_team:team.trim()||null})});setNotice('Đã lưu thay đổi trên máy chủ.');if(!await refresh())setNotice('Đã lưu trên máy chủ; tải lại danh sách chưa thành công.');}
    catch(e){setActionError((e as Error).message);}finally{setSaving(false);}
  }
  async function adjustPriority(){
    if(!current)return;beginAction();setSaving(true);
    try{await api(`/v1/sos/${current.message_id}/priority`,{method:'PATCH',body:JSON.stringify({version:current.version,priority,reason})});setNotice('Đã lưu thay đổi trên máy chủ.');if(!await refresh())setNotice('Đã lưu trên máy chủ; tải lại danh sách chưa thành công.');}catch(e){setActionError((e as Error).message);}finally{setSaving(false);}
  }
  async function exportCsv(){
    beginAction();try{const response=await fetch('/api/v1/export.csv',{headers:{Authorization:`Bearer ${token}`}});if(response.status===401){logout();throw new Error('Phiên đã hết hạn hoặc không còn hợp lệ. Hãy đăng nhập lại.');}if(!response.ok)throw new Error(`HTTP ${response.status}`);const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download='rescuelink-sos.csv';a.click();URL.revokeObjectURL(url);setNotice('Đã tải CSV từ máy chủ.');}catch(e){setActionError((e as Error).message);}
  }
  async function tryAI(){beginAction();setPreview(null);setPreviewBusy(true);try{setPreview(await api('/v1/triage/preview',{method:'POST',body:JSON.stringify({text:previewText,priority:3,needs:[]})}));}catch(e){setActionError((e as Error).message);}finally{setPreviewBusy(false);}}
  if(!token)return <main className="login"><div className="login-art"><span className="eyebrow">KẾT NỐI KHI CẦN NHAU NHẤT</span><h1>Một lời cầu cứu.<br/>Thêm một cơ hội<br/><em>được lắng nghe.</em></h1><p>RescueLink / P2P · Store-and-Forward</p><div className="orbit one"/><div className="orbit two"/></div><form onSubmit={authenticate} className="login-form"><div className="brand">✳ RescueLink</div><span className="drill">MÔI TRƯỜNG DIỄN TẬP</span><h2>{authMode==='login'?'Đăng nhập điều phối':'Khởi tạo quản trị viên'}</h2><p>{authMode==='login'?'Đăng nhập bằng tài khoản cá nhân. Phiên hết hạn sau 8 giờ.':'Chỉ dùng một lần trên database chưa có tài khoản. ADMIN_TOKEN xác nhận quyền khởi tạo.'}</p>{authError&&<p role="alert" style={{color:'#b64731'}}>{authError}</p>}<label>Tên đăng nhập<input value={authUsername} onChange={e=>setAuthUsername(e.target.value)} required minLength={3} maxLength={64} autoComplete="username"/></label><label>Mật khẩu<input type="password" value={authPassword} onChange={e=>setAuthPassword(e.target.value)} required minLength={12} maxLength={256} autoComplete={authMode==='login'?'current-password':'new-password'}/></label>{authMode==='bootstrap'&&<label>ADMIN_TOKEN từ file .env<input type="password" value={inputToken} onChange={e=>setInputToken(e.target.value)} required minLength={24} autoComplete="off"/></label>}<button className="primary" disabled={authBusy}>{authBusy?'Đang xác thực…':authMode==='login'?'Đăng nhập →':'Tạo tài khoản quản trị →'}</button><button type="button" style={{marginTop:12}} onClick={()=>{setAuthMode(authMode==='login'?'bootstrap':'login');setAuthError('');}}> {authMode==='login'?'Chưa có tài khoản? Khởi tạo admin':'Đã có tài khoản? Đăng nhập'}</button><small>v0.2 · Prototype nghiên cứu · Chưa dùng trong cứu hộ thực tế</small></form></main>;
  return <div className="app"><aside className="rail"><div className="symbol">✳</div><span>RL</span><div className="rail-line"/><span className="active-icon">⌖</span><span className="vertical-label">RESCUELINK / ĐIỀU PHỐI</span></aside><main className="workspace">
    <header><div><span className="eyebrow">TRUNG TÂM HỖ TRỢ THIÊN TAI</span><h1>Tổng quan cứu trợ</h1></div><div className="header-actions"><span>{authUser||'Phiên cũ'} · {authRole||'admin'}</span><span className="drill">DIỄN TẬP</span><button onClick={logout}>Đăng xuất</button></div></header>
    {authRole==='admin'&&<details className="account-panel"><summary>Quản lý tài khoản</summary><form onSubmit={createAccount}><input placeholder="Tên đăng nhập mới" value={newUsername} onChange={e=>setNewUsername(e.target.value)} required minLength={3} maxLength={64}/><input type="password" placeholder="Mật khẩu (ít nhất 12 ký tự)" value={newPassword} onChange={e=>setNewPassword(e.target.value)} required minLength={12} maxLength={256}/><select value={newRole} onChange={e=>setNewRole(e.target.value as 'operator'|'admin')}><option value="operator">Điều phối viên</option><option value="admin">Quản trị viên</option></select><button>Tạo tài khoản</button>{accountMessage&&<span role="status">{accountMessage}</span>}</form></details>}
    <section className="metrics">{[['Tổng SOS',stats?.total||0],['Cần xác minh',stats?.statuses.NEW||0],['P1 đang mở',stats?.open_priorities['1']||0],['Đã phân công',stats?.statuses.ASSIGNED||0]].map(([label,value])=><div className="metric" key={label}><span>{label}</span><strong>{value}</strong></div>)}</section>
    <div className="sync-line"><span className={error?'dot bad':'dot'}/>{error?`Mất đồng bộ: ${error}`:lastRefresh?`Cập nhật ${date(lastRefresh)} · kiểm tra mỗi 5 giây`:'Đang kết nối…'}<b> Trang {Math.floor(offset/100)+1} · {items.length}/{total} kết quả.</b><button disabled={offset===0} onClick={()=>{setSelected(null);setOffset(Math.max(0,offset-100));}}>Trang trước</button><button disabled={offset+100>=total} onClick={()=>{setSelected(null);setOffset(offset+100);}}>Trang sau</button><button onClick={refresh}>Tải lại</button><button onClick={exportCsv}>Xuất CSV (tối đa 10.000)</button></div>
    {actionError&&<div role="alert">Thao tác chưa thành công: {actionError}</div>}
    {notice&&<div role="status">{notice}</div>}
    <section className="operations"><section className="inbox"><div className="panel-heading"><h2>Yêu cầu hỗ trợ</h2><span>{filtered.length}</span></div><input placeholder="Tìm toàn bộ nội dung, địa điểm…" value={search} onChange={e=>changeSearch(e.target.value)} aria-label="Tìm SOS"/><select value={filter} onChange={e=>changeFilter(e.target.value)} aria-label="Lọc trạng thái"><option value="ALL">Tất cả trạng thái</option>{Object.entries(statuses).map(([k,v])=><option value={k} key={k}>{v}</option>)}</select><div className="cards">{filtered.map(i=><button key={i.message_id} className={`sos-card ${selected===i.message_id?'selected':''}`} onClick={()=>setSelected(i.message_id)}><div className="card-top"><span className={`badge p${i.effective_priority}`}>P{i.effective_priority}</span><span>{statuses[i.status]}</span></div><h3>{i.body.location_text}</h3><p>{i.body.text}</p><footer><span>{i.body.people_count} người</span><span>{new Date(i.received_at_ms).toLocaleTimeString('vi-VN')}</span></footer></button>)}{!lastRefresh&&!error&&<p role="status">Đang tải SOS…</p>}{!filtered.length&&lastRefresh!==null&&<div className="empty"><span>⌁</span><h3>Chưa có yêu cầu</h3><p>Tạo SOS trên app hoặc chạy script seed_demo.py để kiểm tra luồng dữ liệu.</p></div>}</div></section>
    <MapPanel items={filtered} onSelect={setSelected}/>
    <section className="detail">{!current?<div className="empty"><span>↖</span><h3>Chọn một SOS</h3><p>Xem thông tin, xác minh và phân công đội hỗ trợ.</p></div>:<><div className="panel-heading"><h2>Chi tiết yêu cầu</h2><span className={`badge p${current.effective_priority}`}>P{current.effective_priority}</span></div><span className="state">{statuses[current.status]}</span><h3>{current.body.location_text}</h3><p className="message">{current.body.text}</p><div className="tags">{current.body.needs.map(n=><span key={n}>{needNames[n]||n}</span>)}</div><dl><dt>Số người</dt><dd>{current.body.people_count}</dd><dt>Tạo trên điện thoại</dt><dd>{date(current.body.created_at_ms)}</dd><dt>Trung tâm tiếp nhận</dt><dd>{date(current.received_at_ms)}</dd><dt>Tọa độ</dt><dd>{current.body.latitude===null?'Chưa có GPS':`${current.body.latitude}, ${current.body.longitude}`}</dd><dt>Sai số vị trí</dt><dd>{current.body.accuracy_m===null?'Chưa xác định':`${current.body.accuracy_m} m`}</dd>{current.body.location_captured_at_ms&&<><dt>Vị trí ghi nhận lúc</dt><dd>{date(current.body.location_captured_at_ms)}</dd></>}</dl><div className="ai-note"><b>Ưu tiên gợi ý sau đối chiếu: P{current.ai.suggested_priority}</b><p>Lớp từ nội dung: P{current.ai.text_priority}. Mức này có thể được nâng bởi luật an toàn, nhu cầu và mức người gửi khai báo.</p><ClassScores scores={current.ai.class_scores}/><p>{current.ai.reasons.join(' ')}</p><small>{current.ai.model_version} · Điểm cao nhất chưa hiệu chuẩn: {current.ai.confidence==null?'không có':(current.ai.confidence*100).toFixed(1)+'%'} · Cần người trực xác minh.</small></div>{current.status!=='RESOLVED'&&<div className="priority-editor"><label>Mức điều phối (nguồn gửi: P{current.body.priority})<select value={priority} onChange={e=>setPriority(Number(e.target.value))}><option value={1}>P1 — Khẩn cấp</option><option value={2}>P2 — Hỗ trợ sớm</option><option value={3}>P3 — Thông tin</option></select></label><input placeholder="Lý do điều chỉnh (bắt buộc)" value={reason} onChange={e=>setReason(e.target.value)} maxLength={250}/><button disabled={saving||reason.trim().length<3} onClick={adjustPriority}>Lưu mức điều phối</button></div>}{current.status==='VERIFIED'&&<label>Đội nhận nhiệm vụ<input value={team} onChange={e=>setTeam(e.target.value)} placeholder="Ví dụ: Đội diễn tập 01" maxLength={100}/></label>}{current.assigned_team&&<p>Đội: <b>{current.assigned_team}</b></p>}{current.status!=='RESOLVED'&&<button className="primary" onClick={advance} disabled={saving||(current.status==='VERIFIED'&&!team.trim())}>{saving?'Đang lưu…':current.status==='NEW'?'Xác nhận đã kiểm tra':current.status==='VERIFIED'?'Phân công đội':'Xác nhận đã hoàn tất'}</button>}<h4>Lịch sử xử lý</h4>{timelineLoading&&<p>Đang tải lịch sử…</p>}{timelineError&&<p role="alert">Không tải được lịch sử: {timelineError}</p>}<ul className="timeline">{timeline.map((e,idx)=><li key={idx}>{statuses[e.event as Status]||(e.event==='PRIORITY_CHANGED'?'Điều chỉnh mức điều phối':'Trung tâm nhận SOS')}<p>{auditDetails(e.details)}</p><small>{date(e.at_ms)}</small></li>)}</ul><small className="technical-id">ID: {current.message_id.slice(0,16)}…</small></>}</section></section>
    <section className="research-panel"><div className="panel-heading"><div><h2>Phân loại SOS bằng AI</h2><p>TF-IDF + Logistic Regression từ dữ liệu tổng hợp. Đây là gợi ý nghiên cứu; không tạo SOS và không đổi mức điều phối.</p></div><span className="drill">CẦN NGƯỜI XÁC MINH</span></div><textarea value={previewText} onChange={e=>{setPreviewText(e.target.value);setPreview(null);}} maxLength={1000} placeholder="Nhập nội dung diễn tập…"/><button onClick={tryAI} disabled={previewBusy||previewText.trim().length<3}>{previewBusy?'Đang phân loại…':'Phân loại thử'}</button>{preview&&<div className="preview-result"><div><b>Ưu tiên gợi ý sau đối chiếu: P{preview.suggested_priority}</b><span>Lớp văn bản: P{preview.text_priority} · {preview.model_version}</span></div><ClassScores scores={preview.class_scores}/><p>{preview.reasons.join(' ')}</p><small>Điểm cao nhất chưa hiệu chuẩn: {preview.confidence==null?'không có':(preview.confidence*100).toFixed(1)+'%'} · Luôn cần người trực xác minh.</small></div>}
      {triageInfoError&&<p className="score-unavailable">Không tải được thông tin model: {triageInfoError}</p>}{triageInfo&&<div className="model-info"><h3>Model đang chạy: {triageInfo.model_version}</h3><p>{triageInfo.algorithm} · {triageInfo.feature_count.toLocaleString('vi-VN')} đặc trưng · ngưỡng rà soát {triageInfo.review_threshold==null?'—':(triageInfo.review_threshold*100).toFixed(0)+'%'}</p>{triageInfo.samples&&<p>Tập chia theo tình huống: train {triageInfo.samples.train}, validation {triageInfo.samples.validation}, test {triageInfo.samples.test} mẫu.</p>}{triageInfo.test_metrics&&<div className="metric-pills"><span>Macro-F1 test tổng hợp {(triageInfo.test_metrics.macro_f1*100).toFixed(1)}%</span><span>Recall P1 {(triageInfo.test_metrics.p1_recall*100).toFixed(1)}%</span><span>Baseline Macro-F1 {(triageInfo.test_metrics.baseline_macro_f1*100).toFixed(1)}%</span><span>Baseline Recall P1 {(triageInfo.test_metrics.baseline_p1_recall*100).toFixed(1)}%</span></div>}<small>Nguồn: {triageInfo.training_source||'không rõ'} · SHA256 tập dữ liệu: {triageInfo.dataset_sha256?.slice(0,16)||'không có'}… · Điểm là chưa hiệu chuẩn; dữ liệu tổng hợp không chứng minh hiệu quả cứu hộ thực tế.</small></div>}
    </section><footer className="page-footer">Dữ liệu diễn tập · Vị trí có thể đã cũ · Giao nhận tin không đồng nghĩa cứu hộ đã đến.</footer>
  </main></div>;
}
createRoot(document.getElementById('root')!).render(<App/>);
