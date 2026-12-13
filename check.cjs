const fs=require('fs'),vm=require('vm'),assert=require('assert')
let db={}
function load(file){
 const nodes={},get=id=>nodes[id]??={value:25,style:{},children:[],appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}}
 const c={document:{getElementById:get,createElement:()=>({setAttribute(k,v){this[k]=v}})},localStorage:{getItem:k=>db[k],setItem(k,v){db[k]=v}},confirm:()=>true}
 vm.runInNewContext(fs.readFileSync(file,'utf8').split('<script>')[1].split('</script>')[0],c)
 return {nodes,c}
}
const {model}=load('index.html').c
assert.deepEqual([0,20,25,100].map(model),[-1,0,.25,4])
let {nodes:n,c}=load('Practice.html')
function pick(id,i){n[id].children[i].onclick()}
pick('subject',0)
n.practice.value='2026-04-12';n.practice.oninput()
for(let i=0;i<27;i++){
 if(i===2)({nodes:n,c}=load('Practice.html'))
 if(i===10){pick('subject',1);n.practice.value='2026-05-01';n.practice.oninput()}
 assert(n.add.disabled)
 assert.equal(n.q.textContent.split(' ')[0],'Q'+String(i+1).padStart(2,'0'))
 pick('answer',0);pick('decision',i%2)
 n.conf.value=i<10?20:80;n.conf.oninput()
 assert(!n.add.disabled)
 n.form.onsubmit({preventDefault(){}})
 assert.equal(JSON.parse(db.readerPracticeV1).rows[i].subject,i<10?'Maths':'Physics')
}
assert.equal(n.q.textContent.split(' ')[0],'Q28')
c.grade(0,'Correct');c.grade(1,'Wrong')
assert(!c.controls({d:'Skip'},1).includes('button'))
assert(n.out.textContent.includes('Correct: 1/1'))
let csv;c.save=(f,t)=>csv=t;n.csv.onclick()
assert(csv.includes('Maths,Q01,Correct')&&csv.includes('Maths,Q02,,2026-04-12,Solo'))
assert(csv.includes('Q01,Correct,2026-04-12'))
assert(csv.includes('Q11,,2026-05-01'))
assert.equal(csv.split('\n').length,28)
assert.equal(n.list.innerHTML,'')
;({nodes:n,c}=load('Practice.html'))
assert.equal(n.q.textContent.split(' ')[0],'Q01')
c.save=(f,t)=>assert.equal(t,csv);n.again.onclick()
pick('decision',1);assert(!n.add.disabled);n.form.onsubmit({preventDefault(){}})
pick('decision',0);pick('answer',1);n.guess.onclick();n.form.onsubmit({preventDefault(){}})
c.document.getElementById('key').value='-B';n.score.onsubmit({preventDefault(){}})
assert(n.out.textContent.includes('Correct: 1/1'))
assert(c.csvText().includes('Skip,,Physics,Q01,,2026-05-01,Solo'))
console.log('27 records, reload, skip, export, recovery and scoring passed')
c.confirm=()=>false
n.clearRecent.onclick()
assert.equal(JSON.parse(db.readerPracticeV1).rows.length,2)
c.confirm=()=>true
n.clearRecent.onclick()
assert(n.clearRecent.disabled && n.csv.disabled && n.results.hidden)
;({nodes:n,c}=load('Practice.html'))
assert.equal(n.list.innerHTML,'')
assert.equal(n.q.textContent.split(' ')[0],'Q01')
assert.equal(n.practice.value,'2026-05-01')
assert.equal(JSON.parse(db.readerPracticeV1).subject,'Physics')
c.save=(f,t)=>assert.equal(t,csv);n.again.onclick()
console.log('Clear, cancel, reload, preferences and last CSV passed')
c.performance={now:()=>1000}
n.today.onclick();pick('person',3)
assert(n.add.disabled)
n.start.onclick()
pick('answer',1);pick('decision',1);n.guess.onclick()
pick('nextStep',0);n.future.value='65';c.performance.now=()=>61000;n.lock.onclick()
assert(n.lock.disabled&&n.person.children[1].disabled)
c.performance.now=()=>121000;pick('review',1)
n.form.onsubmit({preventDefault(){}})
c.document.getElementById('key').value='B';n.score.onsubmit({preventDefault(){}})
function row(idx){const [head,...data]=c.csvText().split('\n');return Object.fromEntries(head.split(',').map((k,i)=>[k,data[idx].split(',')[i]]))}
let x=row(0)
assert.equal(x.participant_id,'p03');assert.equal(x.solve_sec,'120')
assert.equal(x.checkpoint_next_step,'Yes');assert.equal(x.checkpoint_forecast_pct,'65')
assert.equal(x.record_origin,'Timed');assert(!n.origin)
assert.equal(x.checkpoint_sec,'60');assert.equal(x.checkpoint_confidence_pct,'25')
assert.equal(x.skip_best_correct,'1');assert.equal(x.result,'');assert.equal(x.doubted_or_review,'1')
assert(n.out.textContent.includes('0): 0'))
pick('decision',1);n.form.onsubmit({preventDefault(){}})
assert.equal(row(1).solve_sec,'');assert.equal(row(1).record_origin,'Unknown')
assert.equal(row(1).skip_best_correct,'')
console.log('Participant lock, timed checkpoint, skip scoring and provenance passed')
