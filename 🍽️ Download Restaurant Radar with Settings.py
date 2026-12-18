import json,os,secrets,sqlite3,hashlib,hmac,urllib.request,urllib.error
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlsplit,parse_qs
from threading import Lock
DB='restaurant_radar_users.db'; SESSIONS={}; LOCK=Lock(); PORT=8000
HTML = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Restaurant Radar</title><style>
*{box-sizing:border-box}body{margin:0;background:#101b29;color:#f7fbff;font:16px Segoe UI,Arial,sans-serif}.wrap{max-width:1120px;margin:auto;padding:23px}header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #36495c;padding-bottom:20px}.logo{font-size:24px;font-weight:850}.logo span,h1 em{color:#ff9471}button{cursor:pointer;border:0;background:#ff9471;color:#162031;font-weight:bold;border-radius:10px;padding:12px 19px}button.alt{background:#31455e;color:white}button:hover{filter:brightness(1.13)}h1{font-size:clamp(42px,7vw,78px);line-height:1.07;letter-spacing:-2px;margin:25px 0}h1 em{font-style:normal}p{color:#afc1d4;line-height:1.6}.hero{padding:53px 0}.search{display:flex;gap:8px;max-width:790px;background:white;padding:9px;border-radius:15px}.search input{flex:1;border:0;min-width:0;color:#152333;padding:10px 14px;font-size:18px}.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px}.chips button{background:#2b4057;color:white;border:1px solid #53627a}input,select{font:inherit}select{background:#283b52;color:white;border:1px solid #65788e;border-radius:7px;padding:9px}.resultsHead{display:flex;justify-content:space-between;flex-wrap:wrap;gap:15px;align-items:center}.resultsHead h2{margin:15px 0}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:22px}.card,.box{background:#1b2b3e;border:1px solid #3e536a;border-radius:17px;overflow:hidden}.banner{height:104px;background:linear-gradient(120deg,#465d65,#26415e);display:flex;justify-content:space-between;align-items:center;padding:20px;font-size:40px}.banner small{font-size:12px;background:#16283a;padding:9px;border-radius:20px}.cardMain{padding:20px}.cardMain h3{margin:0 0 9px}.muted{font-size:13px;color:#afbece;line-height:1.6}.tags{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}.tag{border-radius:7px;padding:7px;background:#30475e;font-size:12px}.actions{display:flex;gap:8px}.actions button,.actions a{flex:1;text-align:center;padding:11px 3px;font-size:13px;border-radius:8px}.actions a{background:#30475e;color:white;text-decoration:none}.empty{padding:35px;text-align:center;background:#1b2b3e;border:1px dashed #536a83;border-radius:14px;color:#b4c5d4;margin:20px 0}.settings{padding:35px 0}.box{padding:22px;margin:20px 0}.box h3{margin:0}.box input{display:block;background:#101b29;color:white;border:1px solid #62788e;border-radius:9px;padding:12px;margin:12px 0;width:100%;max-width:470px}.box button{margin:5px 7px 5px 0}.note{color:#ffca89;min-height:22px;font-size:14px}footer{text-align:center;color:#879cb3;font-size:12px;padding:35px}.dialogShade{position:fixed;inset:0;background:#010915d9;display:grid;place-items:center;padding:20px}.dialog{max-width:500px;width:100%;background:#203146;border-radius:17px;padding:27px;max-height:90vh;overflow:auto}.detailRow{border-top:1px solid #54677e;padding:12px 0}.detailRow strong{display:block}.detailRow a{color:#ffad8a}.hidden{display:none!important}@media(max-width:900px){.grid{grid-template-columns:repeat(2,1fr)}}@media(max-width:590px){.grid{grid-template-columns:1fr}.search{flex-direction:column}.hero{padding:35px 0}header{gap:10px}.logo{font-size:20px}}
</style></head><body><div class="wrap"><header><div class="logo">🍽 Restaurant<span>Radar</span></div><button id="settingsBtn" class="alt">⚙ Settings</button></header><section class="hero"><p>✦ DISCOVER · EXPLORE · DINE</p><h1>Great food.<br><em>Anywhere you go.</em></h1><p>Find the best-rated restaurants in a city or neighborhood, and get details and directions in one click.</p><form class="search" id="searchForm"><input id="city" required maxlength="120" placeholder="Enter location, e.g. Kolkata" aria-label="Location"><button>Find restaurants →</button></form><div class="chips"><button data-city="Kolkata">Kolkata</button><button data-city="Jamalpur, West Bengal">Jamalpur</button><button data-city="Mumbai">Mumbai</button><button data-city="Delhi">Delhi</button></div></section><section id="results"><div class="resultsHead"><div><h2 id="title">Your dining guide</h2><p id="count">Search a location to discover places.</p></div><div><label><input type="checkbox" id="open"> Open now</label> &nbsp; <select id="sort"><option value="best">Best overall</option><option value="rating">Highest rated</option><option value="reviews">Most reviewed</option></select></div></div><div class="empty" id="notice">Enter a location above to search live restaurant listings.</div><div class="grid" id="cards" aria-live="polite"></div></section><section class="settings hidden" id="settings"><h2>⚙ Settings</h2><button id="closeSettings" class="alt">← Back to restaurants</button><div class="box"><h3>1. Login with Gmail address</h3><p>Register or log in to Restaurant Radar using your Gmail address and a <b>separate website password</b>. Never enter your real Gmail password here. This is local website login, not Google's official sign-in.</p><form id="auth"><input name="name" placeholder="Name (required for registration)" maxlength="70"><input type="email" name="email" placeholder="name@gmail.com" required><input type="password" name="password" placeholder="Website-only password (8+ characters)" minlength="8" maxlength="128" required><button type="submit">Log in</button><button type="button" id="register">Create account</button><button type="button" id="logout" class="alt">Log out</button></form><p class="note" id="authNote" role="status"></p></div><div class="box"><h3>2. Google Maps API key</h3><p>Paste a Google Places API (New) key. It is kept only in your session in server memory, not saved to the database. Restarting the server removes it.</p><form id="keyForm"><input type="password" id="key" placeholder="Google Places API key" required maxlength="300"><button>Save key</button><button type="button" id="removeKey" class="alt">Remove key</button></form><p class="note" id="keyNote" role="status"></p></div><div class="box"><h3>3. My User Profile</h3><p id="profile">No user logged in.</p><button id="refresh" class="alt">Refresh profile</button></div></section></div><footer>Powered by Google Places · Verify restaurant details before visiting.</footer><div id="shade" class="dialogShade hidden"><div class="dialog" role="dialog" aria-modal="true" aria-labelledby="dtitle"><button id="closeDetail" class="alt" style="float:right">✕</button><h2 id="dtitle"></h2><div id="details"></div></div></div><script>
(()=>{const $=id=>document.getElementById(id);let restaurants=[],city='';const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));const url=s=>{try{let u=new URL(s);return u.protocol==='https:'?u.href:''}catch{return ''}};async function request(path,data){let r=await fetch(path,{method:data===undefined?'GET':'POST',headers:{'Content-Type':'application/json'},body:data===undefined?undefined:JSON.stringify(data)}),j=await r.json();if(!r.ok)throw Error(j.error||'Request failed');return j}async function profile(){try{let j=await request('/api/profile');$('profile').textContent=j.email?`Name: ${j.name} | Email: ${j.email} | Joined: ${j.created} | Maps API: ${j.has_key?'Ready':'Not set'}`:`Not signed in. Maps API: ${j.has_key?'Ready':'Not set'}`}catch(e){$('profile').textContent=e.message}}$('settingsBtn').onclick=()=>{$('settings').classList.remove('hidden');$('settings').scrollIntoView({behavior:'smooth'});profile()};$('closeSettings').onclick=()=>{$('settings').classList.add('hidden');scrollTo({top:0,behavior:'smooth'})};async function login(mode){let x=new FormData($('auth'));try{let j=await request('/api/'+mode,Object.fromEntries(x));$('authNote').textContent=j.message;$('auth').elements.password.value='';profile()}catch(e){$('authNote').textContent=e.message}}$('auth').onsubmit=e=>{e.preventDefault();login('login')};$('register').onclick=()=>login('register');$('logout').onclick=async()=>{try{$('authNote').textContent=(await request('/api/logout',{})).message;profile()}catch(e){$('authNote').textContent=e.message}};$('keyForm').onsubmit=async e=>{e.preventDefault();try{$('keyNote').textContent=(await request('/api/key',{key:$('key').value.trim()})).message;$('key').value='';profile()}catch(e){$('keyNote').textContent=e.message}};$('removeKey').onclick=async()=>{try{$('keyNote').textContent=(await request('/api/key',{key:''})).message;profile()}catch(e){$('keyNote').textContent=e.message}};$('refresh').onclick=profile;function rank(p){let n=p.userRatingCount||0;return ((p.rating||0)*n+380)/(n+100)}function render(){let a=restaurants.filter(p=>!$('open').checked||p.currentOpeningHours?.openNow===true),sort=$('sort').value;a.sort((x,y)=>sort==='rating'?(y.rating||0)-(x.rating||0):sort==='reviews'?(y.userRatingCount||0)-(x.userRatingCount||0):rank(y)-rank(x));$('cards').replaceChildren();$('count').textContent=`${a.length} of ${restaurants.length} listed in ${city}`;$('notice').classList.toggle('hidden',a.length>0);if(!a.length)$('notice').textContent=restaurants.length?'No open restaurants found. Turn off the Open now filter.':'No results found for the location.';a.forEach((p,i)=>{let c=document.createElement('article');c.className='card';let map=url(p.googleMapsUri);c.innerHTML=`<div class="banner">${['🍜','🍛','🍕','🍱','🥗'][i%5]}<small>#${i+1} result</small></div><div class="cardMain"><h3>${esc(p.displayName?.text||'Restaurant')}</h3><div class="muted">📍 ${esc(p.formattedAddress||'No address')}</div><div class="tags"><span class="tag">⭐ ${p.rating??'N/A'} (${p.userRatingCount||0})</span>${p.currentOpeningHours?.openNow!==undefined?`<span class="tag">${p.currentOpeningHours.openNow?'🟢 Open':'🔴 Closed'}</span>`:''}</div><div class="actions"><button>Details</button>${map?`<a href="${esc(map)}" target="_blank" rel="noopener">Directions ↗</a>`:''}</div></div>`;c.querySelector('button').onclick=()=>detail(p);$('cards').append(c)})}function detail(p){$('dtitle').textContent=p.displayName?.text||'Restaurant';$('details').replaceChildren();[['Address',p.formattedAddress],['Rating',p.rating?`${p.rating}/5 from ${p.userRatingCount||0} ratings`:null],['Phone',p.nationalPhoneNumber],['Currently',p.currentOpeningHours?.openNow===true?'Open':p.currentOpeningHours?.openNow===false?'Closed':null]].forEach(([k,v])=>{let d=document.createElement('div');d.className='detailRow';let b=document.createElement('strong');b.textContent=k;d.append(b,document.createTextNode(v||'Not available'));$('details').append(d)});[['Website',p.websiteUri],['Maps & directions',p.googleMapsUri]].forEach(([name,link])=>{if(!url(link))return;let d=document.createElement('div');d.className='detailRow';let a=document.createElement('a');a.href=url(link);a.textContent=name+' ↗';a.target='_blank';a.rel='noopener';d.append(a);$('details').append(d)});$('shade').classList.remove('hidden')}$('closeDetail').onclick=()=>$('shade').classList.add('hidden');$('shade').onclick=e=>{if(e.target===$('shade'))$('shade').classList.add('hidden')};$('open').onchange=render;$('sort').onchange=render;document.querySelectorAll('[data-city]').forEach(b=>b.onclick=()=>{$('city').value=b.dataset.city;$('searchForm').requestSubmit()});$('searchForm').onsubmit=async e=>{e.preventDefault();city=$('city').value.trim();if(!city)return;$('title').textContent='Restaurants in '+city;$('notice').classList.remove('hidden');$('notice').textContent='🔎 Finding restaurants…';$('cards').replaceChildren();try{let j=await request('/api/search?location='+encodeURIComponent(city));restaurants=j.places||[];render();$('results').scrollIntoView({behavior:'smooth'})}catch(e){$('notice').textContent='⚠ '+e.message;$('count').textContent='Could not load results'}}})();
</script></body></html>'''

def connect():
 c=sqlite3.connect(DB);c.execute('CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY,name TEXT,salt BLOB,hashed BLOB,created TEXT DEFAULT CURRENT_TIMESTAMP)');return c

def session(h):
 try:
  cookie=SimpleCookie(h.headers.get('Cookie','')); token=cookie.get('rr_session')
  with LOCK:return SESSIONS.get(token.value) if token else None
 except Exception:return None
class Handler(BaseHTTPRequestHandler):
 def reply(self,status,data,html=False,cookie=None):
  b=(data if html else json.dumps(data)).encode();self.send_response(status);self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
  if cookie is not None:self.send_header('Set-Cookie','rr_session='+cookie+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400')
  self.end_headers();self.wfile.write(b)
 def do_GET(self):
  p=urlsplit(self.path)
  if p.path=='/':return self.reply(200,HTML,True)
  if p.path=='/api/profile':
   s=session(self) or {};return self.reply(200,{'email':s.get('email'),'name':s.get('name'),'created':s.get('created'),'has_key':bool(s.get('key') or os.getenv('GOOGLE_MAPS_API_KEY'))})
  if p.path!='/api/search':return self.reply(404,{'error':'Not found'})
  s=session(self) or {};key=s.get('key') or os.getenv('GOOGLE_MAPS_API_KEY','')
  if not key:return self.reply(503,{'error':'Open Settings and enter your Google Places API key.'})
  city=parse_qs(p.query).get('location',[''])[0].strip()
  if not 1<=len(city)<=120:return self.reply(400,{'error':'Enter a valid location.'})
  data=json.dumps({'textQuery':'restaurants in '+city,'includedType':'restaurant','pageSize':20}).encode()
  mask='places.displayName,places.formattedAddress,places.rating,places.userRatingCount,places.googleMapsUri,places.websiteUri,places.nationalPhoneNumber,places.currentOpeningHours.openNow'
  req=urllib.request.Request('https://places.googleapis.com/v1/places:searchText',data=data,method='POST',headers={'Content-Type':'application/json','X-Goog-Api-Key':key,'X-Goog-FieldMask':mask})
  try:
   with urllib.request.urlopen(req,timeout=18) as r:out=json.load(r)
   return self.reply(200,{'places':out.get('places',[])})
  except urllib.error.HTTPError as e:return self.reply(502,{'error':f'Google Places error {e.code}: Check your API key, billing and Places API (New).'})
  except Exception:return self.reply(502,{'error':'Could not contact Google Places.'})
 def do_POST(self):
  path=urlsplit(self.path).path
  if path not in ('/api/login','/api/register','/api/logout','/api/key'):return self.reply(404,{'error':'Not found'})
  origin=self.headers.get('Origin','')
  if origin and origin not in (f'http://localhost:{PORT}',f'http://127.0.0.1:{PORT}'):return self.reply(403,{'error':'Invalid origin'})
  try:
   length=int(self.headers.get('Content-Length',0))
   if not 0<=length<=2048:return self.reply(413,{'error':'Request too large'})
   d=json.loads(self.rfile.read(length))
   if not isinstance(d,dict):raise ValueError()
  except Exception:return self.reply(400,{'error':'Invalid request'})
  if path=='/api/logout':
   try:
    token=SimpleCookie(self.headers.get('Cookie','')).get('rr_session')
    if token:
     with LOCK:SESSIONS.pop(token.value,None)
   except Exception:pass
   return self.reply(200,{'message':'Logged out'},cookie='')
  if path=='/api/key':
   key=str(d.get('key','')).strip()
   if len(key)>300:return self.reply(400,{'error':'Key is too long'})
   try:token=SimpleCookie(self.headers.get('Cookie','')).get('rr_session');token=token.value if token else None
   except Exception:token=None
   with LOCK:
    if not token or token not in SESSIONS:token=secrets.token_urlsafe(32);SESSIONS[token]={}
    SESSIONS[token]['key']=key
   return self.reply(200,{'message':'API key saved in session memory.' if key else 'API key removed.'},cookie=token)
  email=str(d.get('email','')).strip().lower();name=str(d.get('name','')).strip();password=str(d.get('password',''))
  if not email.endswith('@gmail.com') or len(email)>254 or email.count('@')!=1:return self.reply(400,{'error':'Enter a Gmail address.'})
  if not 8<=len(password)<=128:return self.reply(400,{'error':'Use a website password of 8-128 characters.'})
  try:
   with connect() as conn:
    row=conn.execute('SELECT name,salt,hashed,created FROM users WHERE email=?',(email,)).fetchone()
    if path=='/api/register':
     if row:return self.reply(409,{'error':'Account exists; log in.'})
     if not name or len(name)>70:return self.reply(400,{'error':'Enter your display name.'})
     salt=secrets.token_bytes(16);hashed=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000)
     conn.execute('INSERT INTO users(email,name,salt,hashed) VALUES (?,?,?,?)',(email,name,salt,hashed));created='New account'
    else:
     if not row:return self.reply(401,{'error':'Incorrect username or password.'})
     check=hashlib.pbkdf2_hmac('sha256',password.encode(),row[1],600000)
     if not hmac.compare_digest(check,row[2]):return self.reply(401,{'error':'Incorrect username or password.'})
     name=row[0];created=row[3]
   token=secrets.token_urlsafe(32)
   with LOCK:SESSIONS[token]={'email':email,'name':name,'created':created,'key':''}
   return self.reply(200,{'message':'Account created.' if path=='/api/register' else 'Logged in.'},cookie=token)
  except sqlite3.Error:return self.reply(500,{'error':'User database unavailable'})
if __name__=='__main__':
 PORT=int(os.getenv('PORT','8000'));print(f'Open http://localhost:{PORT}');ThreadingHTTPServer(('0.0.0.0',PORT),Handler).serve_forever()

