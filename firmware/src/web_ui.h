#pragma once

const char kIndexHtml[] PROGMEM = R"HTML(
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Night Clock</title>
<style>
:root { --bg:#10141c; --card:#1a2130; --fg:#e8eef8; --acc:#4cc3ff; --mut:#8b97ad; }
*{box-sizing:border-box} body{margin:0;font-family:system-ui,sans-serif;background:var(--bg);color:var(--fg)}
header{padding:1.2rem 1.4rem;border-bottom:1px solid #2a3346}
h1{margin:0;font-size:1.25rem} .sub{color:var(--mut);font-size:.9rem}
main{max-width:820px;margin:0 auto;padding:1rem;display:grid;gap:1rem}
.card{background:var(--card);border-radius:14px;padding:1rem 1.1rem}
.row{display:grid;grid-template-columns:1fr 1fr;gap:.7rem}
label{display:block;font-size:.8rem;color:var(--mut);margin:.45rem 0 .2rem}
input,select{width:100%;padding:.55rem .65rem;border-radius:8px;border:1px solid #33405a;background:#0f1520;color:var(--fg)}
button{background:var(--acc);color:#041018;border:0;border-radius:10px;padding:.7rem 1rem;font-weight:700;cursor:pointer}
.preview{font-variant-numeric:tabular-nums;font-size:2.4rem;letter-spacing:.12em}
.stat{color:var(--mut)}
@media(max-width:640px){.row{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <h1>4-inch RGB Night Clock</h1>
  <div class="sub">Wi-Fi, colour, dimming, buttons, and battery</div>
</header>
<main>
  <section class="card">
    <div class="preview" id="clock">--:--</div>
    <div class="stat" id="live">Loading status…</div>
  </section>
  <section class="card">
    <h2>Time & network</h2>
    <div class="row">
      <div><label>Wi-Fi SSID</label><input id="wifi_ssid"/></div>
      <div><label>Wi-Fi password</label><input id="wifi_password" type="password"/></div>
      <div><label>NTP server</label><input id="ntp_server"/></div>
      <div><label>Timezone preset</label>
        <select id="tz_preset">
          <option value="GMT0BST,M3.5.0/1,M10.5.0/2">UK / Ireland</option>
          <option value="CET-1CEST,M3.5.0,M10.5.0/3">Central Europe</option>
          <option value="EST5EDT,M3.2.0,M11.1.0">US Eastern</option>
          <option value="CST6CDT,M3.2.0,M11.1.0">US Central</option>
          <option value="MST7MDT,M3.2.0,M11.1.0">US Mountain</option>
          <option value="PST8PDT,M3.2.0,M11.1.0">US Pacific</option>
          <option value="AEST-10AEDT,M10.1.0,M4.1.0/3">Australia Eastern</option>
          <option value="custom">Custom POSIX TZ</option>
        </select>
      </div>
    </div>
    <label>POSIX TZ string</label><input id="posix_tz"/>
    <div class="row">
      <div><label>Hour format</label><select id="hour24"><option value="true">24-hour</option><option value="false">12-hour</option></select></div>
      <div><label>Colon</label><select id="colon_blink"><option value="true">Blink</option><option value="false">Steady</option></select></div>
    </div>
  </section>
  <section class="card">
    <h2>Colour & dimming</h2>
    <div class="row">
      <div><label>Day colour</label><input id="day_color" type="color"/></div>
      <div><label>Night colour</label><input id="night_color" type="color"/></div>
      <div><label>Auto night colour</label><select id="auto_night_color"><option value="true">On</option><option value="false">Off</option></select></div>
      <div><label>Night lux threshold</label><input id="night_lux_threshold" type="number" step="0.1"/></div>
      <div><label>Auto dimming</label><select id="auto_dim"><option value="true">On</option><option value="false">Off</option></select></div>
      <div><label>Manual brightness (0=auto)</label><input id="manual_pwm" type="number" min="0" max="4095"/></div>
      <div><label>Min PWM floor</label><input id="min_pwm" type="number" min="1" max="4095"/></div>
      <div><label>Max PWM</label><input id="max_pwm" type="number" min="1" max="4095"/></div>
    </div>
  </section>
  <section class="card">
    <h2>Buttons</h2>
    <div class="row" id="buttons"></div>
    <label>Webhook URL</label><input id="webhook_url" placeholder="http://homeassistant.local:8123/api/webhook/..."/>
  </section>
  <section class="card">
    <button id="save">Save settings</button>
    <button id="sync" style="margin-left:.5rem;background:#9be37a">Sync NTP now</button>
    <div class="stat" id="msg"></div>
  </section>
</main>
<script>
const actions=["none","toggle_web_ui","brightness_boost","cycle_color","show_date","show_battery","toggle_night_mode","manual_ntp_sync","webhook"];
const btnHost=document.getElementById("buttons");
for(let i=0;i<4;i++){
  btnHost.insertAdjacentHTML("beforeend",`<div><label>Button ${i+1} short</label><select id="btn${i}_short">${actions.map(a=>`<option>${a}</option>`).join("")}</select></div>
  <div><label>Button ${i+1} long</label><select id="btn${i}_long">${actions.map(a=>`<option>${a}</option>`).join("")}</select></div>`);
}
function hex(c){return "#"+[c.r,c.g,c.b].map(v=>v.toString(16).padStart(2,"0")).join("")}
function rgb(h){return {r:parseInt(h.slice(1,3),16),g:parseInt(h.slice(3,5),16),b:parseInt(h.slice(5,7),16)}}
async function load(){
  const cfg=await (await fetch("/api/config")).json();
  const st=await (await fetch("/api/status")).json();
  for (const [k,v] of Object.entries(cfg)){
    const el=document.getElementById(k);
    if(!el) continue;
    if(el.type==="checkbox") el.checked=!!v; else el.value=v;
  }
  document.getElementById("hour24").value=String(cfg.hour24);
  document.getElementById("colon_blink").value=String(cfg.colon_blink);
  document.getElementById("auto_night_color").value=String(cfg.auto_night_color);
  document.getElementById("auto_dim").value=String(cfg.auto_dim);
  document.getElementById("day_color").value=hex({r:cfg.day_r,g:cfg.day_g,b:cfg.day_b});
  document.getElementById("night_color").value=hex({r:cfg.night_r,g:cfg.night_g,b:cfg.night_b});
  document.getElementById("clock").textContent=st.time;
  document.getElementById("live").textContent=`Lux ${st.lux.toFixed(2)} · PWM ${st.pwm} · Battery ${st.battery_pct}% (${st.battery_v.toFixed(2)} V) · Wi-Fi ${st.wifi}`;
}
document.getElementById("tz_preset").onchange=e=>{if(e.target.value!=="custom") document.getElementById("posix_tz").value=e.target.value};
document.getElementById("save").onclick=async()=>{
  const day=rgb(document.getElementById("day_color").value);
  const night=rgb(document.getElementById("night_color").value);
  const body={
    wifi_ssid:wifi_ssid.value, wifi_password:wifi_password.value, ntp_server:ntp_server.value,
    posix_tz:posix_tz.value, hour24:hour24.value==="true", colon_blink:colon_blink.value==="true",
    day_r:day.r, day_g:day.g, day_b:day.b, night_r:night.r, night_g:night.g, night_b:night.b,
    auto_night_color:auto_night_color.value==="true", night_lux_threshold:Number(night_lux_threshold.value),
    auto_dim:auto_dim.value==="true", manual_pwm:Number(manual_pwm.value), min_pwm:Number(min_pwm.value),
    max_pwm:Number(max_pwm.value), webhook_url:webhook_url.value
  };
  for(let i=0;i<4;i++){body[`btn${i}_short`]=document.getElementById(`btn${i}_short`).value; body[`btn${i}_long`]=document.getElementById(`btn${i}_long`).value;}
  const res=await fetch("/api/config",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  document.getElementById("msg").textContent=res.ok?"Saved":"Save failed";
};
document.getElementById("sync").onclick=async()=>{await fetch("/api/sync",{method:"POST"}); document.getElementById("msg").textContent="NTP sync requested";};
load(); setInterval(load, 4000);
</script>
</body>
</html>
)HTML";
