// SPDX-License-Identifier: MIT
// Server handler regression checks. No external service, real user or listening socket.
const { test } = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const { createRequire } = require('node:module')
const { DatabaseSync } = require('node:sqlite')
const { randomUUID, generateKeyPairSync } = require('node:crypto')
const req = createRequire(process.cwd() + '/package.json')
const security = req('./build/lib/insecurity')
const { parseXmlString } = req('./build/lib/xml')
const { evaluatePassword } = req('./build/lib/passwordPolicy')
const { reviewsCollection: reviews } = req('./build/data/mongodb')
const db = new DatabaseSync(':memory:')
db.exec('CREATE TABLE Users(id INTEGER, email TEXT, password TEXT, role TEXT, totpSecret TEXT, deletedAt TEXT); CREATE TABLE Products(name TEXT, description TEXT, deletedAt TEXT); CREATE TABLE Baskets(id INTEGER, UserId INTEGER)')
const fixtures = new Map()
const password = 'Test-Only!' + randomUUID() + 'X9'
const actor = id => ({ id, email: 'person' + id + '@example.invalid', role: id === 3 ? 'admin' : 'customer', totpSecret: '' })
for (const id of [1,2,3]) {
  const who = actor(id)
  fixtures.set(id, who)
  db.prepare('INSERT INTO Users VALUES(?,?,?,?,?,NULL)').run(id,who.email,security.hash(password),who.role,'')
  db.prepare('INSERT INTO Baskets VALUES(?,?)').run(id,id)
}
db.prepare('INSERT INTO Products VALUES(?,?,NULL)').run("Farmer's pear",'Pear')
const basketModel = {
  findOne: async ({where}) => {
    assert.deepEqual(Object.keys(where).sort(),['UserId','id'])
    return db.prepare('SELECT * FROM Baskets WHERE id=? AND UserId=?').get(where.id,where.UserId)
  },
  findOrCreate: async ({where}) => [{id:where.UserId},false]
}
let fault=false
const sequelize = {async query(sql, opts) {
  if (fault) throw new Error('test database unavailable')
  assert.ok(opts.bind)
  const stmt=db.prepare(sql)
  return opts.plain ? stmt.get(opts.bind) : [stmt.all(opts.bind)]
}}
function supply(file,value) {
  const path = req.resolve('./build/'+file)
  require.cache[path]={id:path,filename:path,loaded:true,exports:value}
}
supply('models/index',{sequelize})
supply('models/basket',{BasketModel:basketModel})
supply('models/product',{ProductModel:{}})
supply('models/user',{UserModel:{findByPk: async id=>fixtures.get(id)}})
supply('lib/challengeUtils',{solveIf:()=>{}})
supply('data/datacache',{challenges:{}})
const login=req('./build/routes/login').login()
const search=req('./build/routes/search').searchProducts()
const redirect=req('./build/routes/redirect').performRedirect()
const basket=req('./build/routes/basket').retrieveBasket()
const edit=req('./build/routes/updateProductReviews').updateProductReviews()
const show=req('./build/routes/showProductReviews').showProductReviews()
const verifySecond=req('./build/routes/2fa').verify
function invoke(handler, input={}) {
  return new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(new Error('No handler result')),4000)
    const done = body=>{clearTimeout(timer);resolve({status:res.code,body})}
    const res={code:200,__:s=>s,status(n){this.code=n;return this},end:done,json:done,send:done,redirect(url){this.code=302;done(url)}}
    const request={headers:{},query:{},params:{},body:{},__:s=>s,...input}
    Promise.resolve(handler(request,res,e=>{clearTimeout(timer);if(e)reject(e);else done(null)})).catch(e=>{clearTimeout(timer);reject(e)})
  })
}
const access = id=>{
 const user={data:actor(id),bid:id}
 const token=security.authorize(user,id===3)
 security.authenticatedUsers.put(token,user)
 return {authorization:'Bearer '+token}
}
const authA=access(1),authB=access(2),authM=access(3)
const product = {product:'5',author:actor(1).email,authorId:1,message:'Pear',likedBy:[],likesCount:0}
async function review() {return await reviews.insert({...product})}
function change(headers,id,reason) {return invoke(edit,{headers,body:{id,message:'Ripe',moderationReason:reason}})}
test('T01 | incorrect password establishes no session', async ()=>{
  const count=Object.keys(security.authenticatedUsers.tokenMap).length
  const r=await invoke(login,{body:{email:actor(1).email,password:randomUUID()}})
  assert.equal(Object.keys(security.authenticatedUsers.tokenMap).length,count)
  assert.equal(r.status,401); assert.equal(r.body?.authentication,undefined)
})
test('T02 | account and privilege stay bound',async()=>{
  const r=await invoke(login,{body:{email:actor(1).email,password}})
  assert.equal(r.status,200)
  const data=security.verifyAccessToken(r.body.authentication.token).data
  assert.equal(data.role,'customer');assert.equal(data.id,1)
  assert.equal(Object.hasOwn(data,'password'),false)
})
test('T03 | database failure yields no new session',async()=>{
  const count=Object.keys(security.authenticatedUsers.tokenMap).length
  fault=true
  try {await assert.rejects(invoke(login,{body:{email:actor(1).email,password}}),/database unavailable/)} finally {fault=false}
  assert.equal(Object.keys(security.authenticatedUsers.tokenMap).length,count)
})
test('V01 | ordinary quoted product text survives binding',async()=>{
  const r=await invoke(search,{query:{q:"Farmer's"}})
  assert.equal(r.body.data[0].name,"Farmer's pear")
})
test('T28 | ordinary XML document parses',async()=>{
  assert.match(await parseXmlString('<order><item>Pear</item></order>'),/<item>Pear<\/item>/)
})
test('T29 | policy disallows document type declarations',async()=>{
  await assert.rejects(parseXmlString('<!DOCTYPE order><order/>'),/Unsupported XML/)
})
test('T30 | offline parser configuration and size limit',async()=>{
  const s=fs.readFileSync('lib/xml.ts','utf8')
  assert.match(s,/XML_PARSE_NONET/)
  assert.doesNotMatch(s,/xmlRegisterFsInputProviders|XML_PARSE_NOENT|XML_PARSE_DTDLOAD/)
  await assert.rejects(parseXmlString(' '.repeat(1024*1024)+'<order/>'),/Unsupported XML/)
})
const approved='https://github.com/juice-shop/juice-shop'
test('T31 | unlisted route declined',async()=>assert.equal((await invoke(redirect,{query:{to:'https://example.invalid/'}})).status,406))
test('T32 | approved route returned',async()=>assert.deepEqual(await invoke(redirect,{query:{to:approved}}),{status:302,body:approved}))
test('T33 | decision and output share the canonical address',async()=>{
  assert.equal((await invoke(redirect,{query:{to:approved.replace('github.com','GITHUB.COM')}})).body,approved)
  assert.equal(security.redirectDestination(approved+'/other'),undefined)
})
const readBasket=(headers,id)=>invoke(basket,{headers,params:{id}})
test('T34 | buyer reads owned basket',async()=>assert.equal((await readBasket(authA,'1')).body.data.UserId,1))
test('T35 | owner scope excludes other fixture rows',async()=>assert.deepEqual(await readBasket(authB,'1'),{status:404,body:undefined}))
test('T36 | no object is disclosed on a miss',async()=>assert.deepEqual(await readBasket(authA,'50'),{status:404,body:undefined}))
test('T40 | unrelated buyer cannot save an edit',async()=>{
 const id=await review()
 assert.equal((await change(authB,id)).status,403)
 assert.equal((await reviews.findOne({_id:id})).message,'Pear')
})
test('T41 | author can save one record',async()=>{
 const id=await review()
 assert.equal((await change(authA,id)).body.modified,1)
 const row=await reviews.findOne({_id:id})
 assert.equal(row.message,'Ripe');assert.equal(row.editHistory[0].basis,'author')
})
test('T42 | moderation history is appended and private',async()=>{
 const id=await review()
 assert.equal((await change(authM,id)).status,400)
 for (const reason of ['policy review','correction']) assert.equal((await change(authM,id,reason)).status,200)
 const history=(await reviews.findOne({_id:id})).editHistory
 assert.equal(history.length,2);assert.equal(history[1].actorId,3)
 assert.equal(history[0].reason,'policy review');assert.ok(Date.parse(history[1].editedAt))
 const publicRows=(await invoke(show,{headers:authA,params:{id:'5'}})).body.data
 assert.ok(publicRows.some(x=>x._id===id))
 assert.ok(publicRows.every(x=>!Object.hasOwn(x,'editHistory')))
})
const frontend=createRequire(process.cwd()+'/frontend/package.json')
const {JSDOM}=frontend('jsdom')
const template=fs.readFileSync('frontend/src/app/search-result/search-result.component.html','utf8')
function renderText(label) {
  const dom=new JSDOM(template)
  const span=dom.window.document.getElementById('searchValue')
  assert.equal(span.getAttribute('[textContent]'),'searchValue')
  assert.equal(span.hasAttribute('[innerHTML]'),false)
  span.textContent=label
  return span
}
test('T61 | text binding preserves a literal label',()=>assert.equal(renderText('Pear & Lime').textContent,'Pear & Lime'))
test('T62 | label stays one text node',()=>assert.equal(renderText('2 < 3').children.length,0))
test('T63 | standard term remains readable',()=>assert.equal(renderText('apple').textContent,'apple'))
test('T79 | short choice declined',()=>assert.equal(evaluatePassword('short').compliant,false))
test('T80 | generated compliant choice accepted',()=>assert.equal(evaluatePassword('Green!'+randomUUID().slice(0,12)+'9q').compliant,true))
test('T81 | administrator requires enrollment and a verified second factor',async()=>{
  const {generateSecret,generateSync}=req('otplib')
  const strong='Green!'+randomUUID().slice(0,12)+'9q'
  db.prepare('UPDATE Users SET password=? WHERE id=3').run(security.hash(strong))
  const body={email:actor(3).email,password:strong}
  assert.equal((await invoke(login,{body})).status,403)
  const secret=generateSecret()
  db.prepare('UPDATE Users SET totpSecret=? WHERE id=3').run(secret)
  fixtures.get(3).totpSecret=secret
  const p=await invoke(login,{body})
  assert.equal(p.status,401)
  const tmpToken=p.body.data.tmpToken
  assert.equal(security.verifyAccessToken(tmpToken),undefined)
  const r=await invoke(verifySecond,{body:{tmpToken,totpToken:generateSync({secret})}})
  assert.equal(r.status,200)
  assert.deepEqual(security.verifyAccessToken(r.body.authentication.token).amr,['pwd','otp'])
})
test('T88 | verification under an unrelated test key fails',()=>{
 const other=generateKeyPairSync('rsa',{modulusLength:2048})
 const token=req('jsonwebtoken').sign({fixture:true},other.privateKey,{algorithm:'RS256'})
 assert.equal(security.verifyAccessToken(token),undefined)
})
test('T89 | intended recipient, issuer and lifetime required',()=>{
 const jwt=req('jsonwebtoken'),token=security.authorize({data:actor(1)})
 const claims=security.verifyAccessToken(token)
 assert.equal(claims.iss,'juice-shop-api');assert.equal(claims.aud,'juice-shop-web')
 assert.equal(claims.exp-claims.iat,21600)
 const now=Date.now
 try {Date.now=()=>now()+7*3600*1000;assert.equal(security.verifyAccessToken(token),undefined)}finally{Date.now=now}
 assert.throws(()=>jwt.verify(token,security.publicKey,{audience:'another-test-service'}),/audience/)
})
test('T90 | trusted identity works and omits sensitive fields',()=>{
 const tok=security.authorize({data:actor(2)})
 assert.equal(security.verifyAccessToken(tok).data.id,2)
 assert.equal(security.verifyAccessToken(tok).data.totpSecret,undefined)
})

test('SR-27 | a password change validates the current secret and ends prior sessions', async()=>{
  const update=req('./build/routes/changePassword').changePassword()
  const headers=access(2), user=fixtures.get(2)
  user.password=security.hash(password)
  let writes=0
  user.update=async fields=>{writes++;user.password=security.hash(fields.password)}
  const candidate='Green!'+randomUUID().slice(0,12)+'9q'
  const changeTo=(current,value)=>invoke(update,{headers,body:{current,new:value,repeat:value}})
  assert.equal((await changeTo(password,'short')).status,400)
  assert.equal((await changeTo(randomUUID(),candidate)).status,401)
  assert.equal(writes,0)
  assert.equal((await changeTo(password,candidate)).status,200)
  assert.equal(writes,1)
  assert.equal(user.password,security.hash(candidate))
  assert.equal((await changeTo(candidate,candidate)).status,401)
})
