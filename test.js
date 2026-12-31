const assert=require('node:assert/strict')
const {chart,progress,charts}=require('./engine')
for(const bad of [null,undefined,'7','03','-1',3,'NaN','1.1','',{},' 5'])assert.equal(progress(bad),0)
for(let i=0;i<=6;i++)assert.equal(progress(String(i)),i)
for(const bad of [-1,6,3.5,'1'])assert.throws(()=>chart(bad))
// Search simple paths by tile shape alone, without the witness route.
function solve({cells,start,end,stars,n}){
  const path=new Map()
  function visit(i,inlet){
    if(i===end)return cells[i]===inlet&&stars.every(s=>path.has(s))
    if(path.has(i)||!cells[i])return false
    for(const [d,j] of [i-n,i+1,i+n,i-1].entries()){
      if(j<0||j>=cells.length||(d%2&&Math.floor(j/n)!==Math.floor(i/n)))continue
      const out=1<<d
      if(i===start?out!==cells[i]:out===inlet||([5,10].includes(cells[i])!==[5,10].includes(out|inlet)))continue
      path.set(i,inlet|out)
      if(visit(j,1<<((d+2)%4)))return true
      path.delete(i)
    }
    return false
  }
  assert(visit(start,0))
  return path
}
charts.forEach((_,i)=>{
  const g=chart(i),original=g.cells.slice()
  assert(!g.trace().won)
  for(const j of [g.start,g.end,-1,NaN,'0',1.5,100,null])assert(!g.turn(j))
  assert.deepEqual(g.cells,original)
  for(const [j,m] of solve(g)){
    for(let k=0;k<3&&g.cells[j]!==m;k++)g.turn(j)
  }
  assert(g.trace().won)
  assert(!g.turn(g.cells.findIndex((_,j)=>!g.fixed(j))))
  const fresh=chart(i)
  assert.deepEqual(fresh.cells,original)
  let steps=0
  while(!fresh.trace().won){assert(++steps<75);assert(fresh.turn(fresh.hint()))}
  console.log(g.name,steps)
})

// Undo every turn, including the winning one, across all six charts.
charts.forEach((_,i)=>{
  const g=chart(i),states=[]
  assert.equal(g.undo(),false)
  while(!g.trace().won){
    const j=g.hint()
    assert(!g.turn(g.start))
    assert.equal(g.moves,states.length)
    states.push(g.cells.slice())
    assert(g.turn(j))
    assert.equal(g.moves,states.length)
  }
  assert(!g.turn(g.start))
  while(states.length){
    assert(g.undo())
    assert.deepEqual(g.cells,states.pop())
    assert.equal(g.moves,states.length)
    assert(!g.trace().won)
  }
  assert.equal(g.undo(),false)
  assert(g.turn(g.hint()))
  assert.equal(chart(i).moves,0)
})

const {readBest,personalBest}=require('./engine')
for(const raw of [null,undefined,'0','01','-1','1.5',' 2','NaN','1e3','9007199254740992',4]){
  assert.equal(readBest(raw),null)
}
assert.equal(readBest('21'),21)
charts.forEach((_,i)=>{
  const g=chart(i)
  assert.equal(personalBest(null,g),null)
  while(!g.trace().won)assert(g.turn(g.hint()))
  const first=personalBest(null,g)
  assert.equal(first,g.moves)
  assert.equal(personalBest(first+2,g),first)
  assert.equal(personalBest(first,g),first)
  if(first>1)assert.equal(personalBest(first-1,g),first-1)
  g.undo()
  assert.equal(personalBest(first,g),first)
  assert.equal(personalBest(first,chart(i)),first)
})
