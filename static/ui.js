const $=q=>document.querySelector(q), all=q=>[...document.querySelectorAll(q)]
const run=Number(document.body.dataset.run)
let range=Number(sessionStorage.range||0)
function page(){
 let index=all('nav a').findIndex(a=>a.hash===location.hash)
 index=Math.max(index,0)
 all('nav a').forEach((a,i)=>a.classList.toggle('active',i===index))
 all('section').forEach((s,i)=>s.hidden=i!==index)
 $('h1').textContent=$('#crumb').textContent=all('nav a')[index].textContent
 draw()
}
$('#runs').onchange=e=>location.search='?run='+e.target.value
async function control(action,config){
 const result=await fetch('/control',{method:'POST',headers:{'Content-Type':'application/json','X-Lab':'simulation'},body:JSON.stringify({run,action,config})})
 if(!result.ok)return alert(result.status===503?'Worker offline. Check infrastructure.':'Check settings and current run status.')
 if(action==='New')location.href='/'
 else location.reload()
}
all('[data-action]').forEach(b=>b.onclick=()=>control(b.dataset.action))
$('form').onsubmit=e=>{
 e.preventDefault()
 const config=Object.fromEntries(new FormData(e.target))
 for(const k in config)if(k!=='market')config[k]=Number(config[k])
 control('New',config)
}
const canvas=$('canvas'),values=JSON.parse(canvas.dataset.values)
function draw(pointer){
 const w=canvas.clientWidth,h=canvas.clientHeight,d=devicePixelRatio
 if(!w)return
 canvas.width=w*d;canvas.height=h*d
 const ctx=canvas.getContext('2d')
 ctx.scale(d,d)
 all('[data-range]').forEach(b=>b.classList.toggle('active',Number(b.dataset.range)===range))
 const v=values.slice(-range),n=v.length
 if(!n)return
 const low=v.reduce((a,b)=>Math.min(a,b))-.1,high=v.reduce((a,b)=>Math.max(a,b))+.1
 const x=i=>54+(w-66)*i/Math.max(1,n-1),y=a=>10+(h-40)*(high-a)/(high-low)
 ctx.font='11px Arial';ctx.fillStyle='#929eab'
 for(let j=0;j<=4;j++){
  const a=low+(high-low)*j/4
  ctx.fillText('£'+a.toFixed(2),0,y(a)+4)
  ctx.fillRect(54,y(a),w-60,.22)
  const i=Math.round((n-1)*j/4)
  ctx.fillText(values.length-n+i+1,x(i)-8,h-6)
 }
 ctx.beginPath();v.forEach((a,i)=>ctx.lineTo(x(i),y(a)))
 ctx.strokeStyle='#39e2ae';ctx.lineWidth=2;ctx.stroke()
 ctx.lineTo(x(n-1),h-30);ctx.lineTo(x(0),h-30)
 const g=ctx.createLinearGradient(0,0,0,h)
 g.addColorStop(0,'#23d69c55');g.addColorStop(1,'#23d69c00')
 ctx.fillStyle=g;ctx.fill()
 const i=pointer==null?n-1:Math.max(0,Math.min(n-1,Math.round((pointer-54)*(n-1)/(w-66))))
 ctx.beginPath();ctx.arc(x(i),y(v[i]),4,0,7);ctx.fillStyle='#52f2bd';ctx.fill()
 $('#point').textContent='Simulated £'+v[i].toFixed(2)+' · observation '+(values.length-n+i+1)
}
canvas.onpointermove=e=>draw(e.offsetX)
canvas.onpointerleave=window.onresize=()=>draw()
all('[data-range]').forEach(b=>b.onclick=()=>{sessionStorage.range=range=Number(b.dataset.range);draw()})
window.onhashchange=page
page()
if(document.body.dataset.status==='Running')setInterval(()=>{if(!$('section:last-child').hidden||document.hidden||document.activeElement.matches('select'))return;location.reload()},6000)
