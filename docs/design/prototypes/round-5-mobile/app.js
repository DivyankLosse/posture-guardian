const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],L=Landscape,IMG=/*IMG*/{},q=new URLSearchParams(location.search),calm=matchMedia('(prefers-reduced-motion:reduce)');
const dev=$('#dev'),phone=matchMedia('(max-width:600px),(max-height:500px)');
// Holds, labels and full sentences come from yoga/poses/pose_library.yaml. The short "big" cues are new wording for reading at a distance.
// pts: shoulder, elbow, wrist, hip, knee, ankle (left, right), measured on the drawings with the bundled pose model. Display only, never scoring data.
const P={mountain:{n:'Mountain',hold:30,r:.422,big:'Level your shoulders',full:'Level your shoulders.',hint:'Face the camera, far enough back that your whole body is in view.',pts:[[.74,.237],[.29,.239],[.779,.393],[.222,.399],[.858,.513],[.146,.522],[.633,.513],[.379,.516],[.615,.734],[.4,.727],[.595,.909],[.416,.903]]},
tree:{n:'Tree',hold:20,r:.379,big:'Straighten your leg',full:'Straighten your standing leg.',hint:'Face the camera, far enough back that your raised hands are in view.',pts:[[.796,.304],[.421,.305],[.9,.202],[.316,.208],[.939,.106],[.28,.096],[.695,.569],[.461,.557],[.668,.757],[.14,.658],[.602,.928],[.49,.62]]},
'warrior-two':{n:'Warrior Two',hold:20,r:1.147,big:'Bend front knee',full:'Bend your front knee deeper.',hint:'Face the camera, far enough back that both hands and both feet are in view.',pts:[[.605,.252],[.407,.256],[.75,.268],[.263,.263],[.882,.26],[.117,.259],[.554,.587],[.429,.593],[.742,.667],[.276,.749],[.743,.911],[.147,.903]]},
'downward-dog':{n:'Downward Dog',hold:30,r:1.475,big:'Lift your hips',full:'Lift your hips higher into an upside-down V.',hint:'Turn side on to the camera, far enough back that your hands and feet are both in view.',pts:[[.348,.519],[.349,.504],[.258,.728],[.268,.681],[.134,.914],[.164,.847],[.637,.147],[.616,.163],[.802,.495],[.776,.489],[.918,.844],[.897,.818]]},
bridge:{n:'Bridge',hold:25,r:2.298,big:'Lift your hips',full:'Lift your hips higher.',hint:'Lie on your back with your left side to the camera. The camera needs to be low, at about floor height.',pts:[[.731,.801],[.741,.666],[.55,.861],[.562,.715],[.385,.881],[.41,.738],[.411,.457],[.435,.376],[.173,.141],[.195,.142],[.167,.765],[.191,.711]]}};
const BONES=[[0,1],[0,2],[2,4],[1,3],[3,5],[0,6],[1,7],[6,7],[6,8],[8,10],[7,9],[9,11]];
const DAYS=[['Arrive','Mountain. 30 seconds of holding.'],['Ground','Mountain and Tree. 50 seconds of holds.'],['Strength','Warrior Two, Downward Dog and Bridge. 75 seconds of holds.'],['Balance','Tree and Warrior Two. 40 seconds of holds.'],['Rest','Nothing to do on this day.'],['Open','Downward Dog and Bridge. 55 seconds of holds.'],['Whole','All five poses. 2 minutes 5 seconds of holds.']],TODAY=2,PLAN=['warrior-two','downward-dog','bridge'];
const S={os:'ios',ori:'port',theme:'light',cam:'good',mic:'yes',speed:'1',scr:'',place:'floor',voice:false,noCam:false,plan:PLAN,i:0,held:{},swap:false,pip:1,corner:0,sheet:null,sound:false};
const W=()=>dev.clientWidth,H=()=>dev.clientHeight,land=()=>S.ori=='land';

/* spoken guidance: one line every 4 s at most, the same line no sooner than 12 s */
let clock=0,lastAt=-99,lastTx='',lastTxAt=-99;
function speak(t,force){if(!force&&(clock-lastAt<4||(t==lastTx&&clock-lastTxAt<12)))return;lastAt=lastTxAt=clock;lastTx=t;$('#said').textContent='“'+t+'”';
 if(S.sound&&window.speechSynthesis){const v=speechSynthesis.getVoices().find(v=>v.localService&&v.lang.startsWith('en'));if(v){const u=new SpeechSynthesisUtterance(t);u.voice=v;u.rate=.95;speechSynthesis.cancel();speechSynthesis.speak(u)}}}
const buzz=n=>{try{navigator.userActivation?.hasBeenActive&&navigator.vibrate&&navigator.vibrate(n)}catch{}};

/* scenes */
function scene(id,p,o){const el=$(id);let person='';
 if(o.fig){const [fw,fh,cut]=o.fig=='welcome'?[343,1000,.36]:[664,1000,.655],x=o.fx,y=L.py(x)+(o.fig=='welcome'?0:24),h=o.h,w=h*fw/fh,im=a=>`<image href="${IMG[o.fig]}" x="${x-w/2}" y="${y-h}" width="${w}" height="${h}" ${a?`class="breathe" style="clip-path:inset(0 0 ${100-cut*100}% 0);transform-box:fill-box;transform-origin:50% ${cut*100}%"`:`style="clip-path:inset(${cut*100}% 0 0 0)"`}/>`;
  person=`<g class="person"><ellipse cx="${x+14}" cy="${y-4}" rx="${w*(o.fig=='welcome'?.8:.56)}" ry="12" fill="var(--nearS)" opacity=".6"/>${im(0)}${im(1)}</g>`}
 el.innerHTML=L.defs(p)+L.layers(p).map(([n,k,s])=>`<g data-k="${k}">${n=='sun'?'':s}${n=='path'?person:''}${n=='path'&&o.week?L.STOPS.map((x,j)=>`<g class="stop"><ellipse cx="${x}" cy="${L.py(x)+5}" rx="31" ry="18" fill="var(--nearS)" opacity=".55"/><ellipse cx="${x}" cy="${L.py(x)}" rx="30" ry="17" fill="${j<TODAY?'#F2B04E':j==TODAY?'#FFF6DD':'#C9D2AE'}"/><text x="${x}" y="${L.py(x)+6}">${j+1}</text><text class="nm" x="${x}" y="${L.py(x)+42}">${DAYS[j][0]}</text></g>`).join(''):''}</g>`).join('')+`<rect y="0" width="1500" height="1000" filter="url(#${p}grain)" opacity=".2" pointer-events="none"/>`;
 const ls=[...el.querySelectorAll(':scope>[data-k]')].map(e=>[e,+e.dataset.k]),walk=el.querySelector('.walked'),man=el.querySelector('.person');
 if(o.week)walk.setAttribute('stroke-dasharray',`${(L.STOPS[TODAY]-120)/2680*100} 200`);
 return{el,draw(c,t,vb){el.setAttribute('viewBox',vb);el.setAttribute('preserveAspectRatio','xMidYMid slice');const C=L.colours(t);for(const k in C)el.style.setProperty('--'+k,C[k]);ls.forEach(([e,k])=>e.setAttribute('transform',`translate(${(-c*k).toFixed(2)} ${k>1?(land()?150:72):0})`));if(man)man.style.filter=t=='night'?'brightness(.74) saturate(.85)':t>.6?`brightness(${1.02-(t-.5)*.26}) sepia(${(t-.5)*.3})`:''}}}
const FX=L.STOPS[TODAY]+142,home=scene('#sc-home','h',{fig:'welcome',fx:FX,h:322,week:1}),fin=scene('#sc-finish','f',{fig:new URLSearchParams(location.search).get('art')=='flow'?'meditate':'seated-v2',fx:1330,h:300}),wid=scene('#sc-wid','w',{});
const geo=()=>land()?{y:205,h:600,sx:W()*.6}:{y:125,h:790,sx:W()*.27};
let cam=0,day=TODAY;const camFor=i=>L.STOPS[i]-geo().sx*geo().h/H();
function drawHome(){const g=geo(),k=g.h/H(),t=S.theme=='dark'?'night':.1+Math.max(0,Math.min(1,(cam+g.sx*k-L.STOPS[0])/2160))*.5;home.draw(cam,t,`0 ${g.y} ${W()*k} ${g.h}`)}
function drawAll(){drawHome();const g=geo(),k=g.h/H(),fx=land()?W()*.74:W()*.5;fin.draw(1330-fx*k,S.theme=='dark'?'night':.93,`0 ${g.y} ${W()*k} ${g.h}`);wid.draw(820,.35,'0 255 800 380')}
function header(i){day=i;$('#h-k').textContent=`Building strength, day ${i+1} of 7`;$('#h-day').textContent=DAYS[i][0];$('#h-sub').textContent=DAYS[i][1]}
let hr=0;function glide(i,ms=620){if(i!=day)buzz(8);header(i);cancelAnimationFrame(hr);const a=cam,b=camFor(i),s=performance.now();if(calm.matches||!ms){cam=b;drawHome();return}(function f(n){const u=Math.min(1,Math.max(0,(n-s)/ms)),e=1-Math.pow(1-u,4);cam=a+(b-a)*e;drawHome();if(u<1)hr=requestAnimationFrame(f)})(s)}
{const d=$('#drag');let x0=null,c0,vx,lx,lt,mv;d.onpointerdown=e=>{cancelAnimationFrame(hr);x0=lx=e.clientX;c0=cam;vx=0;mv=0;lt=e.timeStamp;d.setPointerCapture(e.pointerId)};
 d.onpointermove=e=>{if(x0==null)return;const k=geo().h/H()/zoom;mv=Math.max(mv,Math.abs(e.clientX-x0));const lo=camFor(0),hi=camFor(6);let c=c0-(e.clientX-x0)*k;if(c<lo)c=lo-(lo-c)*.3;if(c>hi)c=hi+(c-hi)*.3;cam=c;const dt=e.timeStamp-lt;if(dt>0){vx=.7*vx+.3*(e.clientX-lx)/dt;lx=e.clientX;lt=e.timeStamp}drawHome();const i=near(cam);if(i!=day){header(i);buzz(8)}};
 const near=c=>{let b=0;L.STOPS.forEach((_,i)=>{if(Math.abs(camFor(i)-c)<Math.abs(camFor(b)-c))b=i});return b};
 d.onpointerup=d.onpointercancel=e=>{if(x0==null)return;const k=geo().h/H()/zoom;if(mv<6&&e.type=='pointerup'){const r=dev.getBoundingClientRect(),x=cam+(e.clientX-r.left)*k;const i=L.STOPS.findIndex(s=>Math.abs(s-x)<55);glide(i<0?day:i)}else glide(near(cam-vx*190*k));x0=null};
 d.onkeydown=e=>{const s={ArrowRight:1,ArrowLeft:-1}[e.key];if(s){e.preventDefault();glide(Math.max(0,Math.min(6,day+s)));$('#live').textContent=`Day ${day+1}, ${DAYS[day][0]}. ${DAYS[day][1]}`}}}

/* simulated camera */
function camView(el,k){const p=P[k];el.innerHTML=`<div class="b"><img src="${IMG['pose-'+k]}" alt=""><svg viewBox="0 0 1 1" preserveAspectRatio="none">${BONES.map(([a,b])=>`<line x1="${p.pts[a][0]}" y1="${p.pts[a][1]}" x2="${p.pts[b][0]}" y2="${p.pts[b][1]}"/>`).join('')}</svg></div><span class="lb">Simulated<span class="lg"> camera</span></span>`;el.dataset.p=k}
function camFit(el){if(!el.dataset.p)return;const w=el.clientWidth,h=el.clientHeight,r=P[el.dataset.p].r,bh=Math.min(h*.74,w*.8/r),bw=bh*r,b=el.firstChild;b.style.cssText=`width:${bw}px;height:${bh}px;left:${(w-bw)/2}px;bottom:${h*.1}px;transform:${S.cam=='feet'?`translateY(${h*.1+bh*.3}px)`:S.cam=='drift'?`translateY(0) scaleY(.95)`:'none'};transform-origin:50% 100%;opacity:${S.cam=='gone'?0:1}`;el.classList.toggle('off',S.cam=='drift'||S.cam=='feet')}

/* the sun's place on each screen */
function sun(){const w=W(),h=H(),l=land(),s=S.scr,set=(x,y,d,o=1)=>{$('#sun').style.transform=`translate(${x}px,${y}px) scale(${d/400})`;$('#sun').style.opacity=o};const sy=$('#'+(s=='ready'?'ready':'practice')+' .say');
 $('#sun').classList.toggle('timing',s=='practice');$('#floor').classList.toggle('on',s=='practice');
 if(s=='home')l?set(w*.5,80,80):set(w*.81,182,104);else if(s=='finish')l?set(w*.5,84,84):set(w*.86,222,76);
 else if(s=='setup')l?set(w*.36,70,64):set(w*.36,118,74);
 else if(s=='ready'){const y=sy.offsetTop,cx=sy.offsetLeft+sy.offsetWidth/2;R.count!=null?set(cx,y+sy.offsetHeight/2,l?204:226):set(cx,y+24,44)}
 else if(s=='practice')S.swap?set(-400,h/2,200,0):l?set(w*.385,176,286):set(w/2,h*.335,292);else set(w*.8,-160,120,0)}

/* screens */
const HEAD={home:'h-day',poses:'p-h',log:'l-h',setup:'s-h',ready:'r-big',practice:'q-t',finish:'f-h'};
function show(s,focus=true){closeSheet(false);S.scr=s;$$('.scr').forEach(e=>e.classList.toggle('on',e.id==s||e.id==s+'-bg'));$('#tabs').hidden=!['home','poses','log'].includes(s);$$('#tabs button').forEach(b=>b.dataset.go==s?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current'));
 $$('#jump button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.j==s));note();layout();if(focus&&HEAD[s])$('#'+HEAD[s]).focus({preventScroll:true})}
function note(){const n=$('#note'),t={home:'AI concept art: instructor',setup:'AI concept art',practice:'AI concept art. Draft pose, awaiting a yoga teacher',finish:'AI concept art: instructor',poses:'AI concept art. Draft poses, awaiting a yoga teacher'}[S.scr];n.hidden=!t;n.textContent=t||'';const l=land();n.style.cssText=S.scr=='practice'?(l?'left:59px;bottom:22px':'left:0;right:0;margin:0 auto;width:max-content;top:58%'):S.scr=='poses'?'left:20px;bottom:108px':S.scr=='setup'?(l?'left:59px;bottom:22px':'right:12px;top:358px'):l?'right:59px;bottom:22px':S.scr=='home'?'right:14px;top:'+(S.os=='ios'?652:640)+'px':'right:14px;bottom:108px'}
let zoom=1;function layout(){const bare=phone.matches;document.body.classList.toggle('bare',bare);if(bare){S.ori=innerWidth>innerHeight?'land':'port'}
 dev.className=`${S.scr=='out'?'outside ':''}${S.os} ${S.ori} ${S.theme}${S.swap&&S.scr=='practice'?' swapped':''}`;const [w,h]=S.os=='ios'?[390,844]:[412,915],[a,b]=land()?[h,w]:[w,h];
 if(!bare){const st=$('#stage');dev.style.width=a+'px';dev.style.height=b+'px';zoom=Math.min(1.1,(st.clientWidth-56)/a,(st.clientHeight-48)/b);dev.style.transform=`scale(${zoom}) translate(-50%,-50%)`;dev.style.transformOrigin='0 0'}else{zoom=1;dev.style.cssText=''}
 $$('[data-set]').forEach(g=>g.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v==S[g.dataset.set])));$('[data-set=ori]').querySelectorAll('button').forEach(b=>b.disabled=bare);place();settle()}
function settle(){cam=camFor(day);drawAll();sun();camFit($('#rcam'));stageFit();camFit($('#pip'))}
new ResizeObserver(()=>settle()).observe(dev);

function place(){$$('#place button').forEach(b=>{const on=b.dataset.p==S.place;b.setAttribute('aria-checked',on);b.tabIndex=on?0:-1});const f=S.place=='floor';$('#s-img').setAttribute('href',IMG['pose-'+S.plan[Math.min(1,S.plan.length-1)]]);$('#stand').style.opacity=f?0:1;
 $('#phn').style.transform=f?'translate(38px,312px) rotate(-14deg)':'translate(62px,192px)';$('#cone').style.transform=f?'translate(44px,308px) scaleY(1)':'translate(68px,190px) rotate(13deg)';
 const bridge=S.plan.includes('bridge'),side=S.plan.some(k=>P[k].r>1);
 $('#s-copy').textContent=(f?'Lean it on a wall or something heavy, where your hands and feet can’t reach it. ':'Set it at about hip height and make sure the stand can’t tip. ')+(side?'Turn it sideways. ':'Keep it upright. ')+(bridge?(f?'It can stay there for all of today’s poses.':'You will need to lower it before Bridge.'):'');
 const av=S.mic=='yes';$('#v-sub').textContent=av?'Say start, pause, next or repeat':'This phone can’t do it without sending audio away';$('#v-st').textContent=!av?'Not available':S.voice?'On':'Off';
 $('#vo-p').textContent=av?'Say start, pause, resume, next or repeat from your mat. Sunfold listens only while you practise. Your voice is understood on this phone and is never saved.':'This phone would need to send your voice to another company to understand it, so voice control stays off. The countdown starts by itself when Sunfold can see you.';
 $('#vo-go').hidden=!av;$('#vo-go').textContent=S.voice?'Turn off voice control':'Turn on voice control';$('#q-hear').hidden=!(av&&S.voice)}

/* getting ready */
const R={seen:0,count:null,auto:false};
const inView=()=>S.cam=='good'||S.cam=='drift';
function ready(){R.seen=0;R.count=null;R.said=0;const k=S.plan[S.i];camView($('#rcam'),k);show('ready');speak(`${P[k].n}. ${P[k].hint}`,true);drawReady()}
function drawReady(){const k=S.plan[S.i],p=P[k],b=$('#r-big'),c=R.count!=null;b.hidden=c;$('#r-num').hidden=!c;$('#r-go').hidden=c;$('.say',$('#ready'));$('#ready .say').style.paddingTop=c?0:'52px';
 const big=S.noCam?p.n:S.cam=='gone'?p.n:S.cam=='feet'?'Step back':'Hold still',full=S.noCam?p.hint:S.cam=='gone'?p.hint:S.cam=='feet'?'I can’t see your feet.':'I can see all of you.';
 if(c){$('#r-num').textContent=Math.ceil(R.count);$('#r-full').textContent=''}else{if(b.textContent!=big){b.textContent=big;$('#live').textContent=big+'. '+full}$('#r-full').textContent=full}$('#rcam').style.visibility=S.noCam?'hidden':'visible';sun()}
function tickReady(dt){if(R.count==null){if(!S.noCam&&inView()){R.seen+=dt;if(R.seen>=1.2)begin(5,true)}else{R.seen=0;if(!S.noCam&&S.cam=='feet')speak('Step back. I can’t see your feet.')}drawReady()}
 else{if(R.auto&&!inView()){R.count=null;R.seen=0;drawReady();return}const a=Math.ceil(R.count);R.count-=dt;const b=Math.ceil(R.count);if(b!=a&&b>0&&b<=3)speak(String(b),true);if(R.count<=0)practice();else drawReady()}}
function begin(n,auto){R.count=n;R.auto=auto;speak(auto?'I can see you. Starting in five.':`Starting in ${n}.`,true);drawReady()}

/* practice */
const Q={held:0,drift:0,view:''};
for(const k in P)$('#who').insertAdjacentHTML('beforeend',`<img data-p="${k}" src="${IMG['pose-'+k]}" alt="Instructor in ${P[k].n}">`);$('#who').insertAdjacentHTML('afterbegin','<div class="sh"></div>');
function practice(){const k=S.plan[S.i];Q.held=0;Q.drift=0;Q.ten=0;Q.view='';S.paused=false;$('#q-t').innerHTML=`${P[k].n}<small>${S.i+1} of ${S.plan.length}</small>`;camView($('#pip'),k);$$('#who img').forEach(e=>{e.classList.toggle('on',e.dataset.p==k);e.setAttribute('aria-hidden',e.dataset.p!=k)});$('#q-swap').hidden=S.noCam;$('#q-next').setAttribute('aria-label',S.i<S.plan.length-1?'Next pose':'Finish');show('practice');speak('Hold.',true);drawQ()}
function stageFit(){if(!W())return;const k=S.plan[S.i]||'mountain',p=P[k],l=land(),w=W(),h=H(),ti=$('#q-t'),ty=ti.offsetTop+ti.offsetHeight+10,who=$('#who'),pip=$('#pip'),bg=$('.whobg');const size=[[96,128],[126,168],[168,224]][S.pip],[a,b]=l?[size[1]*.9,size[0]*.8]:size,sx=l?parseFloat(getComputedStyle(dev).getPropertyValue('--safeX')):16,ar=l?{x:sx,y:ty,w:w*.64-sx-8,h:h-ty-26}:{x:16,y:ty,w:w-32,h:h*.57-ty};
 const spot=(c,a,b)=>[ar.x+(c&1?ar.w-a:0),ar.y+(c&2?ar.h-b:0)];
 pip.hidden=S.noCam;pip.className=`cam s${S.pip}${S.swap?' big':''}`;
 if(S.swap){Object.assign(pip.style,{left:0,top:0,width:(l?w*.64:w)+'px',height:(l?h:h*.6)+'px'});const [x,y]=spot(S.corner,a,b);bg.hidden=false;Object.assign(bg.style,{left:x+'px',top:y+'px',width:a+'px',height:b+'px'});fig(x+a/2,y+b-12,a*.86,b*.8)}
 else{const [x,y]=spot(S.corner,a,b);if(!pip.classList.contains('drag'))Object.assign(pip.style,{left:x+'px',top:y+'px',width:a+'px',height:b+'px'});bg.hidden=true;l?fig(w*.385,330,w*.46,276):fig(w/2,h*.535,w*.88,h*.36)}
 function fig(x,y,mw,mh){const fh=Math.min(mh,mw/p.r);who.style.cssText=`left:${x}px;top:${y}px`;$$('#who img').forEach(e=>e.style.height=Math.min(mh,mw/P[e.dataset.p].r)+'px');$('#who .sh').style.width=fh*p.r*1.02+'px'}
 requestAnimationFrame(()=>camFit(pip));setTimeout(()=>camFit(pip),340)}
function drawQ(){const k=S.plan[S.i],p=P[k],left=Math.max(0,Math.ceil(p.hold-Q.held)),lost=!S.noCam&&!inView(),slip=!S.noCam&&Q.drift>=1,view=lost?S.cam:slip?'drift':'hold',num=view=='hold';
 $('#sun .pr').setAttribute('stroke-dasharray',`${Math.min(100,Q.held/p.hold*100)} 200`);$('#sun').classList.toggle('held',!num);$('#q-num').textContent=left;
 if(view!=Q.view){Q.view=view;$('#q-num').hidden=!num;const b=$('#q-big');b.hidden=num;b.textContent=view=='feet'?'Step back':view=='gone'?'I can’t see you':p.big;$('#q-full').textContent=num?(S.noCam?'Timed only. No corrections without the camera.':''):view=='feet'?`I can’t see your feet. ${left} seconds left when you’re back.`:view=='gone'?`The timer is waiting, with ${left} seconds left.`:`${p.full} ${left} seconds left.`;$('#live').textContent=num?'Holding. '+left+' seconds left':b.textContent;camFit($('#pip'))}}
function tickQ(dt){if(S.sheet)return;const p=P[S.plan[S.i]];if(S.noCam||S.cam=='good'){Q.held+=dt;Q.drift=0}else if(S.cam=='drift')Q.drift+=dt;else Q.drift=0;
 if(!S.noCam&&S.cam=='drift'&&Q.drift>=1)speak(p.full);if(!S.noCam&&S.cam=='feet')speak('Step back. I can’t see your feet.');if(!S.noCam&&S.cam=='gone')speak('I can’t see you. The timer is waiting.');
 if(!Q.ten&&p.hold-Q.held<=10&&p.hold>12){Q.ten=1;speak('Ten seconds.')}drawQ();if(Q.held>=p.hold)next(true)}
function next(done){const k=S.plan[S.i];S.held[k]=Math.min(P[k].hold,Math.max(S.held[k]||0,Q.held));if(S.i<S.plan.length-1){S.i++;ready();if(done)speak(`Done. Next, ${P[S.plan[S.i]].n}. ${P[S.plan[S.i]].hint}`,true)}else end()}
function end(early){const v=Object.entries(S.held).filter(([,s])=>s>=1),t=Math.floor(v.reduce((a,[,s])=>a+s,0)+.01),full=S.plan.every(k=>(S.held[k]||0)>=P[k].hold-.01),single=S.plan!==PLAN;$('#f-h').textContent=full?(single?`${P[S.plan[0]].n}, done`:'Day three, finished'):'A good place to stop';
 $('#f-sub').textContent=v.length?`You held ${v.length==1?'one pose':v.length==2?'two poses':'three poses'} for ${t} seconds.${full&&!single?' Balance is next, whenever you are ready.':''}`:'Nothing was held this time. It will be here tomorrow.';if(!phone.matches)S.ori='port';show('finish');speak($('#f-h').textContent+'.',true)}
function startSession(plan){S.plan=plan;S.i=0;S.held={};S.swap=false;S.pip=plan.some(k=>P[k].r>1)?0:1;S.corner=0;R.count=null;show('setup')}
function enter(noCam){S.noCam=noCam;closeSheet(false);if(!phone.matches&&S.plan.some(k=>P[k].r>1))S.ori='land';ready()}
function swap(){S.swap=!S.swap;$('#q-swap').setAttribute('aria-pressed',S.swap);$('#q-swap').setAttribute('aria-label',S.swap?'Show instructor large':'Show camera large');layout()}
{const pip=$('#pip');let s=null;pip.onpointerdown=e=>{if(S.swap)return;s={x:e.clientX,y:e.clientY,l:pip.offsetLeft,t:pip.offsetTop,m:0,vx:0,vy:0,lx:e.clientX,ly:e.clientY,lt:e.timeStamp};pip.setPointerCapture(e.pointerId)};
 pip.onpointermove=e=>{if(!s)return;const dx=(e.clientX-s.x)/zoom,dy=(e.clientY-s.y)/zoom;s.m=Math.max(s.m,Math.hypot(dx,dy));if(s.m<6)return;pip.classList.add('drag');pip.style.left=s.l+dx+'px';pip.style.top=s.t+dy+'px';const dt=e.timeStamp-s.lt||1;s.vx=(e.clientX-s.lx)/dt;s.vy=(e.clientY-s.ly)/dt;s.lx=e.clientX;s.ly=e.clientY;s.lt=e.timeStamp};
 pip.onpointerup=pip.onpointercancel=()=>{if(!s)return;const m=s.m;pip.classList.remove('drag');if(m>=6){const cx=pip.offsetLeft+pip.offsetWidth/2+s.vx*150,cy=pip.offsetTop+pip.offsetHeight/2+s.vy*150,mx=land()?W()*.32:W()/2,my=land()?H()/2:H()*.36;S.corner=(cx>mx?1:0)+(cy>my?2:0);pip.dataset.moved=1;setTimeout(()=>delete pip.dataset.moved,50)}s=null;stageFit()};
 pip.onclick=()=>{if(pip.dataset.moved||S.swap)return;S.pip=(S.pip+1)%3;stageFit();$('#live').textContent='Camera view '+['small','medium','large'][S.pip]};
 pip.onkeydown=e=>{const d={ArrowLeft:[1,0],ArrowRight:[1,1],ArrowUp:[2,0],ArrowDown:[2,2]}[e.key];if(d&&!S.swap){e.preventDefault();S.corner=S.corner&~d[0]|d[1];stageFit()}}}

/* sheets */
let opener=null;function openSheet(n){if(S.sheet)closeSheet(false);opener=document.activeElement;S.sheet=n;$('#sh-'+n).classList.add('on');$('#veil').classList.add('on');$$('.scr,#tabs').forEach(e=>e.inert=true);$('#sh-'+n+' h2').focus({preventScroll:true})}
function closeSheet(f=true){if(!S.sheet)return;$('#sh-'+S.sheet).classList.remove('on');$('#veil').classList.remove('on');$$('.scr,#tabs').forEach(e=>e.inert=false);S.sheet=null;if(f&&opener&&opener.isConnected)opener.focus({preventScroll:true})}
function pause(){const k=S.plan[S.i];$('#pa-p').textContent=`${P[k].n}, ${Math.max(0,Math.ceil(P[k].hold-Q.held))} seconds left.`;openSheet('pause');speak('Paused.',true)}
function resume(){closeSheet();speak('Hold.',true)}
function outside(m){show('out');$('#o-lock').hidden=m=='widget';$('#o-wid').hidden=m!='widget';$$('#jump button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.j==m));S.out=m;B=134;drawAct()}
let B=134;function drawAct(){if(S.out=='widget')return;$('#act').innerHTML=S.out=='lock'?`<div class="dial"></div><div class="m"><b>Practice paused</b><small>Downward Dog, 14 seconds left. The camera is off while your phone is locked.</small></div><button class="go" id="act-go">Open</button>`:`<div class="dial"></div><div class="m"><b>Breathing</b><small>In for four, out for six</small></div><span class="tm" id="act-t"></span>`;const g=$('#act-go');if(g)g.onclick=()=>{S.plan=PLAN;S.i=1;S.held={'warrior-two':20};S.noCam=false;if(!phone.matches)S.ori='land';ready()};tickAct(0)}
function tickAct(dt){const e=$('#act-t');if(!e)return;B=Math.max(0,B-dt);const c=Math.ceil(B);e.textContent=Math.floor(c/60)+':'+String(c%60).padStart(2,'0')}

/* wiring */
$('#plist').innerHTML=Object.entries(P).map(([k,p])=>`<button class="row" data-one="${k}"><span class="im"><img src="${IMG['pose-'+k]}" alt=""></span><span><b>${p.n}</b><small>Hold for ${p.hold} seconds, ${['downward-dog','bridge'].includes(k)?'side on':'facing the camera'}</small></span></button>`).join('');
$('#days').innerHTML=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'].map((d,i)=>`<button aria-pressed="${[0,2,4].includes(i)}" aria-label="${d}">${d[0]}</button>`).join('');$$('#days button').forEach(b=>b.onclick=()=>b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')!='true'));
$$('[data-one]').forEach(b=>b.onclick=()=>startSession([b.dataset.one]));$('#start').onclick=()=>{buzz(12);startSession(PLAN)};
$$('[data-go]').forEach(b=>b.addEventListener('click',()=>b.dataset.go=='setup'?startSession(PLAN):show(b.dataset.go)));$$('[data-sheet]').forEach(b=>b.onclick=()=>openSheet(b.dataset.sheet));$$('[data-close]').forEach(b=>b.onclick=()=>closeSheet());$('#veil').onclick=()=>S.sheet=='pause'?resume():closeSheet();
$$('[data-back]').forEach(b=>b.onclick=back);function back(){if(S.sheet)return S.sheet=='pause'?resume():closeSheet();if(S.scr=='practice')return pause();if(S.scr=='ready'&&S.i==0){if(!phone.matches)S.ori='port';return show('setup')}if(S.scr=='ready')return practice(),pause();if(S.scr!='home'){if(!phone.matches)S.ori='port';show('home')}}
addEventListener('keydown',e=>{if(e.key=='Escape')back();if(e.key=='Tab'&&S.sheet){const f=$$('#sh-'+S.sheet+' button:not([hidden]),#sh-'+S.sheet+' input'),a=document.activeElement;if(e.shiftKey&&(a==f[0]||a.tagName=='H2')){e.preventDefault();f.at(-1).focus()}else if(!e.shiftKey&&a==f.at(-1)){e.preventDefault();f[0].focus()}}});
$('#place').onclick=e=>{const b=e.target.closest('button');if(b){S.place=b.dataset.p;place()}};$('#place').onkeydown=e=>{if(/Arrow/.test(e.key)){e.preventDefault();S.place=S.place=='floor'?'stand':'floor';place();$('#place [aria-checked=true]').focus()}};
$('#a-yes').onclick=()=>enter(false);$('#a-no').onclick=()=>enter(true);$('#vo-go').onclick=()=>{S.voice=!S.voice;place();closeSheet()};$('#r-go').onclick=()=>begin(10,false);$('#q-pause').onclick=pause;$('#q-swap').onclick=swap;$('#q-next').onclick=()=>next(false);$('#pa-go').onclick=resume;$('#pa-end').onclick=()=>{const k=S.plan[S.i];S.held[k]=Math.max(S.held[k]||0,Q.held);closeSheet(false);end(true)};
$$('[data-set]').forEach(g=>g.onclick=e=>{const b=e.target.closest('button');if(!b)return;S[g.dataset.set]=b.dataset.v;if(g.dataset.set=='mic'&&b.dataset.v=='no')S.voice=false;layout();if(S.scr=='ready')drawReady();if(S.scr=='practice')drawQ();note()});
$('#voice').onclick=e=>{const b=e.target.closest('button');if(!b)return;const w=b.textContent;if(!S.voice||S.mic=='no'||!['ready','practice'].includes(S.scr)){$('#said').textContent=S.mic=='no'?'Voice control is not available on this phone.':!S.voice?'Voice control is off. Turn it on while setting up.':'Sunfold listens only while you practise.';return}
 if(S.scr=='ready')w=='Start'&&R.count==null?begin(5,false):w=='Repeat'&&speak(P[S.plan[S.i]].hint,true);else if(w=='Pause'&&!S.sheet)pause();else if((w=='Resume'||w=='Start')&&S.sheet=='pause')resume();else if(w=='Next'&&!S.sheet)next(false);else if(w=='Repeat')speak(P[S.plan[S.i]].hint,true)};
$('#sound').onclick=e=>{S.sound=!S.sound;e.target.setAttribute('aria-pressed',S.sound);if(S.sound&&!(window.speechSynthesis&&speechSynthesis.getVoices().some(v=>v.localService)))$('#said').textContent='No on-device voice found in this browser.'};
$('#sim').onclick=()=>document.body.classList.toggle('open');$('#stage').addEventListener('pointerdown',()=>document.body.classList.remove('open'));
function jump(j){S.noCam=false;if(['widget','lock','breath'].includes(j)){if(!phone.matches)S.ori='port';return outside(j)}if(['ready','practice'].includes(j)){S.plan=PLAN;S.i=1;S.held={'warrior-two':20};if(!phone.matches&&!q.has('ori'))S.ori='land';return j=='ready'?ready():practice()}if(j=='finish'){S.plan=PLAN;S.held={'warrior-two':20,'downward-dog':30,bridge:25};return end()}if(!phone.matches&&!q.has('ori'))S.ori='port';if(j=='setup')return startSession(PLAN);show(j)}
$$('#jump button').forEach(b=>b.onclick=()=>{q.delete('ori');jump(b.dataset.j)});
let last=0;function frame(n){const dt=Math.min(.1,(n-last)/1000||0)*+S.speed;last=n;clock+=dt;if(!freeze){if(S.scr=='ready')tickReady(dt);else if(S.scr=='practice')tickQ(dt);else if(S.scr=='out')tickAct(dt)}requestAnimationFrame(frame)}
// URL options for repeatable captures: s, os, ori, theme, cam, held, sheet, swap, pose, freeze
let freeze=q.has('freeze');document.body.classList.add('boot');S.pip=0;for(const k of['os','ori','theme','cam','mic','place'])if(q.has(k))S[k]=q.get(k);if(/Android/.test(navigator.userAgent)&&!q.has('os'))S.os='android';
header(TODAY);layout();jump(q.get('s')||'home');if(q.has('ori')){S.ori=q.get('ori')}if(q.has('pose')){S.i=+q.get('pose');S.scr=='ready'?ready():practice()}if(q.has('voice'))S.voice=true;if(q.has('held')){Q.held=+q.get('held');Q.drift=S.cam=='drift'?2:0;Q.view=''}if(q.has('swap'))S.swap=true;if(q.has('count')){R.count=+q.get('count');drawReady()}layout();if(S.scr=='practice')drawQ();if(q.has('sheet'))q.get('sheet')=='pause'?pause():openSheet(q.get('sheet'));addEventListener('resize',layout);if(!q.has('shot'))setTimeout(()=>document.body.classList.remove('boot'),120);requestAnimationFrame(frame);
