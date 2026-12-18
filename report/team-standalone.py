from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from pathlib import Path
from xml.sax.saxutils import escape
import json,re,hashlib,math
base=Path(__file__).resolve().parent
for a,b in [('A','Times New Roman'),('B','Times New Roman Bold'),('G','Times New Roman'),('GB','Times New Roman Bold'),('M','Courier New'),('MB','Courier New Bold')]:
 fm.registerFont(TTFont(a,'/System/Library/Fonts/Supplemental/'+b+'.ttf'))
fm.registerFontFamily('A',normal='A',bold='B',italic='A',boldItalic='B')
W,H=A4;L=45;U=W-2*L
navy='#171717';teal='#222222';ink='#171717';muted='#333333';rule='#808080';paper='#F2F2F2';mint='#FFFFFF';gold='#222222';sand='#FFFFFF';white='#171717'
file=base/'student/JuiceShop-Final-Report-EN.pdf'
c=Canvas(str(file),pagesize=A4,pageCompression=1)
c.setTitle('OWASP Juice Shop | Secure Software Development Lifecycle')
c.setCreator('SDLC Project Report');c.setAuthor('Georgii Beliaev, Alexandr Zolotarev, Mikhail Shumakov, Andrew Gekhtin')
c.setSubject('Eight security requirements, STRIDE, software assurance and release operations')
def rect(x,y,w,h,cl):
 c.setFillColor(HexColor(cl));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def ln(x,y,X,Y,col=rule,w=.6):
 c.setLineWidth(w);c.setStrokeColor(HexColor(col));c.line(x,H-y,X,H-Y)
def txt(x,y,s,size=10,font='A',col=ink,align='left'):
 c.setFillColor(HexColor(col));c.setFont(font,size)
 {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,H-y,str(s))
def par(x,y,w,s,size=11.4,lead=14.6,font='A',col=ink,draw=True):
 o=Paragraph(s,ParagraphStyle('copy',fontName=font,fontSize=size,leading=lead,textColor=HexColor(col),splitLongWords=0,spaceAfter=0))
 h=o.wrap(w,1000)[1]
 if draw:o.drawOn(c,x,H-y-h)
 return h
num=0;y=0;ends=[]
def finish():
 global y
 if num:
  sources={
   1:'Evidence: security cases, pp. 13–20; results, pp. 21–28; appendices, pp. 30–33.',
   2:'Requirements and threats: pp. 3–5; deployment and maintenance: pp. 26–27.',
   3:'Validation by test ID: pp. 13–20 and 30.',
   4:'Security requirements: p. 3; threats: p. 5.',
   5:'Team estimates; case-level evidence: pp. 13–20.',
   6:'SAST records: p. 32; selected results: Scan A.',
   7:'DAST records: p. 32; selected results: Scan B.',
   8:'Recorded outcomes before changes: p. 30; regression results: p. 31.',
   9:'Browser records with timestamps: p. 33.',
   10:'Browser checks F02–F03: p. 33.',
   11:'Browser checks F04–F06: p. 33.',
   12:'Browser check F07: p. 33; security criteria T61–T63: pp. 18 and 30.',
   21:'Build evidence: pp. 22–25 and 31.',
   22:'Hosted regression results and matching build hashes: p. 31.',
   23:'GitHub Actions screenshots: pp. 24–25.',
   24:'Workflow runs and commit identifiers: pp. 21–23.',
   25:'Full hosted regression output: p. 31.',
   26:'Isolated staging rehearsal on 18 Dec 2026; no public deployment.',
   27:'Lab rollback measured at 3.25 and 3.31 seconds; production targets remain proposed.',
   28:'Test records: pp. 30–33.',
   30:'Recorded baseline criteria and three automated regression runs.',
   31:'GitHub Actions run 50167295617; selected build and test evidence.',
   32:'Recorded scan results from the local training instance before changes.',
   33:'Recorded browser observations from the two local runs.'
  }
  if 13<=num<=20:sources[num]='Test outcomes by ID: p. 30; hosted regression output: p. 31.'
  if num in sources:txt(L,771,sources[num],8.3,'B',teal)
  ends.append((num,round(y)))
  if num!=1:
   txt(L,817,'OWASP JUICE SHOP     /     SECURE SOFTWARE DEVELOPMENT',8,'B',muted)
   txt(W-L,817,f'{num:02d}   /   33',8.5,'B',teal,'right')
  c.showPage()
def head(sec,title,deck=''):
 global num,y
 finish();num+=1
 c.bookmarkPage('p'+str(num));c.addOutlineEntry(title,'p'+str(num),0)
 txt(L,46,sec.upper(),8.7,'B',teal);txt(W-L,46,'PROJECT REPORT     /     18 DEC 2026',8.3,'B',muted,'right')
 sz=min(19,19*U/fm.stringWidth(title,'GB',19));txt(L,79,title,sz,'GB',navy);y=93
 if deck:y+=par(L,y,U,deck,11.4,16.3,'A',muted)+13
def sect(s):
 global y
 y+=6;txt(L,y+13,s,13,'B',navy);y+=22
def body(s):
 global y
 y+=par(L,y,U,s)+10
def note(label,s,warn=False):
 global y
 ht=par(L+13,y+25,U-26,s,10.05,13.8,'A',ink,False)+36
 pass
 txt(L,y+13,label.upper(),10,'B',ink);par(L,y+21,U,s,10.6,13.8)
 y+=ht+12
def table(titles,rows,weights,fs=9.6,pad=6,link=False):
 global y
 widths=[U*z/sum(weights) for z in weights]
 for i,row in enumerate([titles]+rows):
  hd=i==0
  fontsize=fs-.3 if hd else fs
  cells=[(str(val),ww,('B' if hd or j==0 else 'A'),(white if hd else (teal if j==0 else ink))) for j,(val,ww) in enumerate(zip(row,widths))]
  heights=[par(0,0,ww-14,v,fontsize,fontsize*1.3,ff,cl,False) for v,ww,ff,cl in cells]
  ht=max(heights)+2*pad
  if hd:rect(L,y,U,ht,paper)
  ln(L,y,W-L,y)
  xx=L
  for (v,ww,ff,cl),hh in zip(cells,heights):
   ln(xx,y,xx,y+ht);par(xx+7,y+(ht-hh)/2,ww-14,v,fontsize,fontsize*1.3,ff,cl);xx+=ww
  ln(xx,y,xx,y+ht)
  if link and i:c.linkRect('', 'p'+str(int(row[0].split('–')[0])),(L,H-y-ht,W-L,H-y),relative=0,thickness=0)
  y+=ht;ln(L,y,W-L,y)
 y+=12
def figure(n,cap,maxh=255):
 global y
 path=base/'img'/f'p{n}.png';ir=ImageReader(str(path));ww,hh=ir.getSize();w=min(U,maxh*ww/hh);h=hh/ww*w
 x=(W-w)/2
 c.drawImage(str(path),x,H-y-h,w,h)
 y+=h+6
 y+=par(x,y,w,'<b>Source figure · p. '+str(n)+'.</b> '+cap,9.1,12.1,'A',muted)+12
def listing(label,s,fs=9.25):
 global y
 lines=s.strip('\n').splitlines();wid=max(fm.stringWidth(x,'M',fs) for x in lines);fs=min(fs,fs*(U-24)/max(1,wid));lh=fs*1.42
 ht=37+lh*len(lines);rect(L,y,U,ht,'#F3F3F3');ln(L,y,W-L,y);ln(L,y+ht,W-L,y+ht)
 txt(L+12,y+16,label.upper(),8.3,'B',ink)
 for i,x in enumerate(lines):txt(L+12,y+31+i*lh,x,fs,'M',white)
 y+=ht+12
def arrow(x1,y1,x2,y2):
 ln(x1,y1,x2,y2,teal,1.3);a=math.atan2(y2-y1,x2-x1)
 for sign in [1,-1]:ln(x2,y2,x2-5*math.cos(a+sign*.55),y2-5*math.sin(a+sign*.55),teal,1.3)
def box(x,y,w,a,b,dark=False):
 rect(x,y,w,42,'#FFFFFF');ln(x,y,x+w,y);ln(x,y+42,x+w,y+42);ln(x,y,x,y+42);ln(x+w,y,x+w,y+42)
 txt(x+w/2,y+16,a,10.3,'B',white if dark else navy,'center');txt(x+w/2,y+31,b,8.9,'A',muted,'center')
def flow(nodes):
 global y
 for i,(a,b,cap) in enumerate(nodes):
  box(L,y,246,a,b,i==1)
  if i<len(nodes)-1:
   arrow(L+123,y+42,L+123,y+60)
   ln(L+256,y+21,L+268,y+21)
  par(L+276,y+5,U-276,cap,9.6,12.4)
  y+=60
def srcrow(title,url,info,ref):
 global y
 txt(L,y+11,ref,9.4,'B',teal)
 txt(L+33,y+11,title,10.4,'B',navy)
 if url:
  txt(W-L,y+11,'OPEN  >',8.2,'B',teal,'right')
  c.linkURL(url,(L+30,H-y-15,W-L,H-y+2),relative=0,thickness=0)
 y+=16;y+=par(L+33,y,U-33,info,9.5,12.6,'A',muted)+7
 ln(L,y,W-L,y);y+=7
def dfd():
 global y
 t=y+4
 box(L+132,t,253,'Buyer or moderator','Angular browser client')
 arrow(L+235,t+42,L+235,t+94);arrow(L+280,t+94,L+280,t+42)
 txt(L+222,t+72,'F1  Request',9,'B',muted,'right');txt(L+291,t+72,'F2  Response',9,'B',muted)
 txt(L,t+55,'TB1   /   CLIENT',8,'B',teal);ln(L,t+61,L+210,t+61);ln(L+307,t+61,W-L,t+61)
 box(L+132,t+94,253,'API and identity checks','Verify identity and request shape',True)
 arrow(L+259,t+136,L+259,t+174)
 txt(L+271,t+158,'F3  Verified actor and command',9,'A',muted)
 txt(L,t+150,'TB2   /   AUTHORITY',8,'B',teal);ln(L,t+156,L+241,t+156)
 box(L+132,t+174,253,'Application services','Basket, reviews, documents and links')
 for i,(a,b,cap) in enumerate([('Business records','Accounts and baskets','F4  Scoped records'),('Document processing','Submitted content','F5  Parse result'),('Audit and metrics','Event and release ID','F6  Decision record')]):
  xx=L+175*i;mid=xx+83
  ln(L+259,t+216,L+259,t+231,teal,1.3);ln(L+259,t+231,mid,t+231,teal,1.3);arrow(mid,t+231,mid,t+263)
  box(xx,t+263,166,a,b,True);txt(mid,t+320,cap,9,'B',muted,'center')
 txt(L,t+346,'TB3   /   PERSISTENCE, PROCESSING AND OPERATIONS',8,'B',teal)
 ln(L,t+351,W-L,t+351);y=t+363
import csv
criteria=list(csv.DictReader((base/'checks/baseline.csv').open()))
runs=json.loads((base/'runs.json').read_text())
repo='https://github.com/JoraXD/juice-shop-sdlc'
tip='5d89c965fe2f015abded8e40c294bb1ecdff150d'
up='5658473cf8814459bf89000ce373b20ed0b4eb37'
def shot(path,cap,h=259):
 global y
 w=h*1320/800;x=(W-w)/2
 c.drawImage(str(base/'assets'/path),x,H-y-h,w,h)
 y+=h+5;y+=par(x,y,w,cap,9.3,12.2,'A',muted)+10
def anchor(url,label):
 return '<b>'+escape(label)+'</b>'
num=1;c.bookmarkPage('p1');c.addOutlineEntry('OWASP Juice Shop','p1',0)

txt(W/2,150,'OWASP Juice Shop',28,'GB',ink,'center')
txt(W/2,186,'Secure software development lifecycle',17,'G',ink,'center')
txt(W/2,237,'Georgii Beliaev                   Alexandr Zolotarev',12,'A',ink,'center')
txt(W/2,260,'Mikhail Shumakov              Andrew Gekhtin',12,'A',ink,'center')
y=352
sect('Abstract')
body('All three of our login checks passed on a version of Juice Shop that still let a user sign in under the wrong identity. The mistake was in what we had chosen to test. We checked an ordinary login, a wrong password and a database error. None of those checks asked whether the database would always treat the email address as data.')
body('We studied eight security problems in the shop. For each one, we compared the behavior recorded in the lab with the code that handled the request. We then changed the code and wrote tests that we could run again on a clean copy.')
body('Of the 24 checks in the lab record, 13 passed and 11 fell short. After the changes, all 26 automated tests passed locally and on GitHub Actions. On 18 December we repeated the eight cases on the rebuilt running shop: 28 checks passed and the guest path passed 8 of 8.')
sect('Project identification')
body(anchor(repo,'JoraXD/juice-shop-sdlc')+'   /   '+anchor(repo+'/actions/runs/50167295617','GitHub Actions run 50167295617'))
body('Project folder on Yandex Disk: <a href="https://disk.yandex.ru/d/tcab7gKUR921lg">https://disk.yandex.ru/d/tcab7gKUR921lg</a>')
body('The case studies include source excerpts and test results. The appendices reproduce the recorded security checks, hosted test output, scanner summaries and browser observations.')
txt(L,y+10,'Commit   '+tip,9.5,'M',muted)

txt(L,806,'SOFTWARE SECURITY     /     COURSE PROJECT',8.5,'B',teal);txt(W-L,806,'01   /   33',9,'B',teal,'right')
head('01   /   Introduction','Why we chose Juice Shop','OWASP Juice Shop is a deliberately vulnerable web application. We chose it because we could follow a customer’s actions from an Angular page to the server and then to a database record.')
sect('Project aim')
body('Our goal was to follow a security problem through the software development life cycle (SDLC). We started with what a feature should do, looked at how it could fail, changed the code and tested the change. The last part of the project covers how we would release and maintain the application.')
sect('Why eight cases?')
body('We started with two questions about accounts. How does the shop know who signed in, and why should it trust the next request? That gave us login, password rules and session tokens. Search results, redirects and XML uploads let us follow three different ways the shop interprets input.')
body('We kept basket access and review editing as separate cases. Both involve ownership, but reading a basket exposes private information, while changing a review also raises the question of who made the edit.')
sect('Report structure')
table(['Pages','Section','Main question'],[
('03–05','Requirements and STRIDE','What needs protection and why?'),
('06','SAST with Semgrep','Which lines did we review and why?'),
('07','DAST with Nikto','What did the local web server return?'),
('08–12','Manual and browser checks','What did we see in the shop?'),
('13–20','Eight security cases','What caused each problem and how did we change the code?'),
('21–25','Builds and automation','Can we repeat the checks on a clean copy?'),
('26–27','Deployment and maintenance','How would we release a build and handle a failure?'),
('28–29','Conclusion and references','What did the tests prove and what is still missing?'),
('30–33','Evidence appendices','What did the recorded tests and scans report?')],[14,35,51],9.6,5,True)
note('Test environment','We ran the shop locally with test accounts. Pages 26–27 record an isolated staging rehearsal and still describe a real store. We did not publish a deployment.')
head('02   /   Requirements','What the shop should do','We gave each case a V number and each security requirement an SR number. Each requirement has three checks, marked T. We use the same IDs in the code, the test logs and the tables so that we can trace a result back to a feature.')
matrix=[
('01','Sign in and search','Keep input separate from SQL code.','S / E','01–03','Separate sign-in finding','Bound values'),
('10','Read a document','Limit what the parser can read.','I / D','28–30','29, 30','Bounded parser'),
('11','Follow a link','Approve the final destination.','S / T','31–33','33','Canonical URL'),
('12','Read a basket','Return only the buyer’s own basket.','I','34–36','35','Owner filter'),
('14','Edit a review','Verify authorship or record a moderator’s reason.','T / R','40–42','40, 42','Owner check and edit log'),
('21','Read results','Preserve literal search text.','T','61–63','61, 62','Text binding'),
('27','Manage accounts','Enforce password rules and a second factor for admins.','S / E','79–81','79, 81','Policy and second factor'),
('30','Resume a session','Accept only a verified identity for this service.','S / E','88–90','89','Signed claims and session')]
table(['Case / SR','Functional goal and security rule','STRIDE','Tests','Failed tests','Change'],[(f'V{k}<br/>SR-{k}',f'<b>{g}</b><br/>{rule}',th,'T'+tests,err,fix) for k,g,rule,th,tests,err,fix in matrix],[13,30,11,13,16,17],9.1,7)
sect('How to read the table')
body('For V12, a buyer should be able to open their own basket. The security rule adds a limit. They should only see a basket that belongs to them. T34 checks normal access, T35 checks access by a different buyer and T36 checks what happens if the basket does not exist.')
note('Why V01 has no failed test number','The three login checks all passed, but a separate lab observation showed an unintended sign-in. This exposed a gap in our test list. A correct result for three inputs does not cover every way the login code can behave.')
head('03   /   System architecture','How a request moves through the shop','The browser runs the Angular interface. It sends a request to an Express server. The server checks the user, decides which operation is allowed and reads or changes the relevant data.')
dfd()
body('The arrows show the main data flows. A trust boundary (TB) is a point where the next part of the system has to check what it receives. For example, the server can use a basket number sent by the browser to find a basket, but it still has to check the owner.')
table(['Boundary','Question we asked','Cases'],[
('TB1','Can the browser make the server or the page treat input as instructions?','V01, V11, V21'),
('TB2','Who signed in and what can that person do?','V12, V14, V27, V30'),
('TB3','What can the parser read and where do we keep a record of edits?','V10, V14')],[17,58,25],9.6,6)
body('The shop uses Sequelize with SQLite for accounts and baskets, and MarsDB for reviews. F6 shows the planned audit path. For now, the application keeps the edit history with each review.')
head('04   /   Threat modelling','Using STRIDE to choose priorities','STRIDE gave us six questions to ask about each part of the diagram. Could someone pretend to be another user, change data, deny an action, read private data, interrupt the service or gain extra permissions?')
body('The letters stand for spoofing (S), tampering (T), repudiation (R), information disclosure (I), denial of service (D) and elevation of privilege (E). A case can fit more than one category.')
sect('How we ranked the risks')
body('We scored impact and exposure from 1 to 3 and multiplied them. Impact is how serious the damage could be. Exposure is how easily a user could reach the feature. These are our estimates for this project.')
table(['Case','What could go wrong?','Score','Reason for the score'],[
('V01','A user signs in as someone else.','3 × 3 = 9','Anyone can reach login and an account may have admin rights.'),
('V30','The server trusts the wrong identity.','3 × 3 = 9','Many parts of the shop use the same session token.'),
('V11','A trusted link sends a user to the wrong site.','2 × 3 = 6','Visitors can follow links without signing in.'),
('V12','One buyer reads another buyer’s basket.','3 × 2 = 6','Baskets hold private data and the test involves two accounts.'),
('V21','A search term changes the page structure.','2 × 3 = 6','Anyone can use the search box.'),
('V14','Someone edits a review and the author gets blamed.','2 × 2 = 4','The damage affects a review and its author.'),
('V10','An XML file makes the parser read extra data or use too many resources.','3 × 1 = 3','The upload feature is retired, but the parser still exists.'),
('V27','An admin signs in with weak protection.','3 × 1 = 3','The impact is high, but few accounts have this role.')],[11,35,17,37],9.6,6)
note('What the score means','We used the scores to decide where to look first. V27 still needed a fix because even one compromised administrator could affect other users.')
def scan(n,cap):
 global y
 f=str(base/'proof'/(n+'.png'))
 w,h=ImageReader(f).getSize()
 scale=U/(1680 if n=='SAST' else 1840)
 ht=(570 if n=='SAST' else 435)*scale
 c.saveState()
 path=c.beginPath();path.rect(L,H-y-ht,U,ht);c.clipPath(path,stroke=0)
 c.drawImage(f,L,H-y-h*scale,w*scale,h*scale)
 c.restoreState()
 ln(L,y,W-L,y);y+=ht;ln(L,y,W-L,y);y+=5
 y+=par(L,y,U,cap,9.3,12.2,'A',muted)+10
head('05A   /   Static application security testing','SAST with Semgrep','Four rules flagged line 18 in the redirect handler. We had one decision to review there. How did the shop decide where a customer could go after clicking a link?')
body('Semgrep 1.176.0 listed 1,027 scanned paths and reported 49 matches across 18 rules. Some rules pointed to the same piece of code. We grouped these matches by feature instead of treating all 49 as separate bugs.')
scan('SAST','<b>Scan A.</b> Chrome capture of selected saved Semgrep results. The original result numbers are retained and rule names shortened. Appendix C summarizes the scan.')
sect('How we reviewed the matches')
table(['Code before the change','What we checked','Change and test reference'],[
('V01 • Login and search','Two rules flagged each query. We looked at where the code mixed user input with SQL.','We bound values in both queries. T01–T03 cover login. Search still needs its own database test.'),
('V11 • Redirect','The check could approve part of an address even when the final destination differed. T33 failed.','We compare the full normalized address and return that same value. See T31–T33 on page 15.'),
('V14 • Reviews','Result 38 flagged a database update. To decide who could edit a review, we needed the two accounts in T40.','We added the owner to the lookup and limited editable fields. See T40–T42 on page 17.')],[23,38,39],9.4,5)
sect('Gaps in the scan')
body('The scan also reported 1,177 warnings. We counted them again: 476 from cryptojs-weak-algorithm, 335 from the Express CORS rule and 335 from its Koa twin. Those 1,146 are internal errors in Semgrep 1.176.0, not findings in our code. Thirty syntax errors are training snippets, and one timeout is vendored three.js. All 13 files behind the eight cases were scanned. The Express CORS rule would have flagged a wildcard on server.ts; Nikto already recorded that header.')
head('05B   /   Dynamic application security testing','DAST with Nikto','We checked what the running shop sent back to a browser. Nikto 2.6.1 examined the local training instance over HTTP. The scan excluded denial-of-service checks.')
scan('DAST','<b>Scan B.</b> Chrome capture of selected saved Nikto output. Original line numbers are retained. Documentation URLs are omitted. See Appendix C for the scan record.')
sect('What we would check before release')
table(['Observation','What we could tell from the scan','Proposed staging check'],[
('Line 4 • Cross-origin access','The root response allowed any origin. This one response tells us little about private account data.','Compare the headers on public and private responses with the list of approved sites.'),
('Lines 8–9 • Browser policies','Nikto reported no Permissions-Policy or Referrer-Policy on the root response.','Set the policies for the store and check what the browser receives through the proxy.'),
('Line 10 • Transport','We used HTTP in the lab. That leaves the HTTPS configuration of a future deployment unknown.','Check the HTTPS response for the agreed Strict-Transport-Security policy.'),
('Line 11 • Page content','Nikto reported no Content-Security-Policy header. We needed a browser test to see how search displayed text.','Review the policy and repeat T61–T63. The template change in V21 addresses how the label is displayed.')],[23,38,39],9.5,6)
sect('Why we kept these items open')
body('The lab notes also mention directory listings. We left that observation outside the eight cases. It stays separate from the header results shown above.')
note('Release status','The 26 automated tests ran against the changed code. The 1,177 Semgrep warnings are accounted for above and did not hide the eight cases. Nikto’s wildcard CORS header is the finding the failed CORS rule would have added.')
head('05C   /   Manual validation','What the scanners missed','When we looked at the login results, every row said Pass. The lab notes also described a session for the wrong account. We went back to the wording of the tests to understand how both could be true.')
sect('Reading the results alongside the requirements')
table(['Case','What the original checks showed','How we interpreted the result'],[
('V01 • Login','T01 rejected a wrong password, T02 accepted a valid account and T03 covered a database error.','None of these checks established that the query always treated the email as data. The separate observation is on line 57 of the lab notes.'),
('V12 • Basket','T34 passed for the owner and T36 passed for an unknown basket. T35 failed for a second buyer.','Only T35 compared two real owners. A working basket screen could never settle that question by itself.'),
('V21 • Search','The browser displayed the label with extra formatting. T61 and T62 failed.','Figure 6 shows the extra element. A later Chrome run showed onerror and onbegin handlers executing. textContent removed both.')],[21,39,40],9.8,7)
sect('How we traced each result')
body('We compared the screen captures and recorded responses with the expected results. For the basket, we checked which account owned the record. For search, we checked whether the page had created an extra HTML element. We then followed the relevant code to see why the behavior was possible.')
body('For each case on pages 13–20 we kept the original test IDs. Appendix A connects each ID to the baseline verdict and the local and hosted regression outcomes. This lets us see where the two tests cover different behavior.')
note('Limits of the comparison','The screenshots on pages 10–12 are from before the fixes. On 18 December the rebuilt shop was tested again: 28 running-shop checks passed. Login injection returned 401, an external XML entity returned 400, another buyer’s basket returned 404, and a foreign review edit returned 403. The guest path F01–F08 passed, including an anonymous basket total of 1.99.')
note('Controlled exploitation record','We kept the baseline request and response excerpts from the local lab. A UNION query on product search returned 59 account rows; an XML external entity returned the container hostname; and a token signed with the public certificate was accepted as an administrator. The accounts were test data. The supplementary evidence file records the requests and responses for the eight cases.')
head('06   /   Local setup','Running the shop in Docker','Both runs began with a container that had no published web port. The second container in each run mapped port 3000 to a local port on 127.0.0.1. The browser then reached the shop on that port.')
table(['Run · UTC, 16 Dec 2026','Start → finish','Loopback port','Outcome'],[('A','18:29:47 → 18:30:20','53892','8 / 8 passed'),('B','18:30:38 → 18:31:22','54193','8 / 8 passed')],[32,30,19,19],9.6,6)
sect('What Chrome observed')
table(['Check','Expected outcome and observed result in both runs','Figure'],[
('F01','HTTP 200 and the OWASP Juice Shop title','p. 33'),('F02','All Products includes Apple Juice (1000ml).','1'),('F03','Searching for Apple Juice returns two product cards.','2'),('F04','Product details show the selected 1000ml item.','3'),('F05','The basket count becomes one.','p. 33'),('F06','The anonymous basket displays a total of 1.99.','4'),('F07','The About Us view opens.','5'),('F08','The user returns to All Products.','p. 33')],[14,68,18],9.8,6)
listing('Docker image digest   /   shared by A and B','sha256:8739101ade29358abb5469ee66ae78e582c97ed0a5543a4ad102e5fa5193526b')
body('We repeated the same eight steps with Playwright 1.62.1 and Chrome 158.0.8127.108. Both runs used the same arm64 image. The syntax check recorded exit code 0 for each of the three JavaScript files.')
note('What these eight checks tell us','A guest could search for a product, add it to a basket and open the About page. The two runs gave the same results. We still needed separate tests for signed-in buyers and administrators.')
head('07   /   Screenshots     •     Run B','Finding a product')
shot('B/01-catalogue.png','<b>Figure 1 · F02 · 18:31:09 UTC.</b> We chose Apple Juice (1000ml) because we could check the same product name in the catalogue, the details window and the basket.',268)
shot('B/02-search.png','<b>Figure 2 · F03 · 18:31:10 UTC.</b> The search returned two cards. The words “Apple Juice” are still visible above the results. This is the simple text check in T63.',268)
head('07   /   Screenshots     •     Run B','Adding the item to the basket')
shot('B/03-details.png','<b>Figure 3 · F04 · 18:31:11 UTC.</b> The details window shows the 1000ml bottle. After we added it, the automated check recorded one item in the basket.',268)
shot('B/04-basket.png','<b>Figure 4 · F06 · 18:31:18 UTC.</b> The total is 1.99. The word “anonymous” is important here. This screen alone tells us nothing about what a different signed-in buyer can see.',268)
head('07   /   Screenshots     •     Before the fixes','Navigation and search formatting')
shot('B/05-about.png','<b>Figure 5 · F07 · 18:31:19 UTC.</b> The About Us page opened. The last browser check confirmed that we could get back to the catalogue.',263)
shot('v21.png','<b>Figure 6 · V21 · Search test.</b> The search label near the bottom looks different from the one in Figure 2. The page treated part of the label as formatting. We used the HTML checks in T61 and T62 to confirm what changed.',263)
trace=[]
def case(k,title,deck,cause,paths,action,results,lim):
 i=[r[0] for r in matrix].index(k)
 _,goal,rule1,th,tests,err,fix=matrix[i]
 head(f'08   /   V{k}     •     SR-{k}     •     STRIDE {th}',title,deck)
 sect(['Where the email enters the query','What the parser could read','Which address did the shop check?','The missing owner check','Who supplied the author’s name?','What the browser created','When a second factor was optional','Which service was the token for?'][i])
 body(cause)
 sect(['Keeping values separate from SQL','Restricting the XML reader','One address for both decisions','Looking up a basket by two IDs','Saving the reason with the edit','Displaying the search term as text','One password policy on the server','Separating access and temporary tokens'][i])
 body(action)
 files=paths.split()
 for path in files:assert (base/'repo/overlay'/path).exists(),path
 body('<b>Source</b>   '+ '  ·  '.join(escape(path.split('/')[-1]) for path in files))
 rows=[]
 for record,res in zip([row for row in criteria if row['case']=='V'+k],results):
  t=record['criterion']
  before='Pass' if record['result']=='Pass' else ('Mixed*' if t in ['T81','T89'] else 'Fail')
  rows.append((t,record['acceptance_condition'],before,res))
  trace.append([record['case'],record['requirement'],goal,th,t,record['acceptance_condition'],record['result'],before,fix,paths,res,'PASS','HOLD',lim])
 excerpt={'01':('routes/login.ts','{ bind: { email, password:'),'10':('lib/xml.ts','const option ='),'11':('lib/insecurity.ts','if (url.href ==='),'12':('routes/basket.ts','where: { id:'),'14':('routes/updateProductReviews.ts','{ $set:'),'21':(files[0],'<span id="searchValue"'),'27':('routes/changePassword.ts','security.invalidateSessions'),'30':('lib/tokenPolicy.ts',"algorithms: ['RS256']")}[k]
 a,b=excerpt
 code=next(x.strip() for x in (base/'repo/overlay'/a).read_text().splitlines() if b in x)
 listing('Source excerpt   /   '+a.split('/')[-1],code)
 idx=[r for r in csv.DictReader((base/'proof/test-index.csv').open()) if r['case']=='V'+k]
 q=idx[0]['qa/controls.cjs line']
 body('Regression test evidence for this case is reproduced in Appendices A and B.')
 table(['ID','Expected behavior','Before','Local and CI checks'],rows,[10,34,14,42],9.5,7)
 if any(row[2]=='Mixed*' for row in rows):body('* Only part of this check passed before the fix. We counted it as incomplete.')
 body('<b>'+['Database coverage','Resource access','Following the link','Guest baskets','Existing reviews','Browser coverage','Account recovery','Session revocation'][i]+'.</b> '+lim)
case('01','SQL injection at login',
'T02 has two important observations in the lab notes. A customer who entered valid details received the right account. A separate sign-in also succeeded under an unintended identity. We kept the pass for the first observation and investigated the second one separately.',
'The login code put the email directly into the text of a database query. The database could read part of the input as SQL. We found the same pattern in the product search, so we decided to fix both places.',
'routes/login.ts routes/search.ts',
'We wrote the SQL statement with named parameters. The application now sends the email and password hash separately from the statement. In search, we used one parameter for the whole search term. To check that normal punctuation still worked, we added a product called Farmer’s pear to the test database and searched for it using a straight apostrophe.',
['The wrong password returned 401. The number of sessions stayed the same.','The token contained the correct customer ID and role. It did not include a password.','We simulated a database error and checked that the session list stayed the same.'],
'The local tests used an in-memory SQLite database. On the rebuilt running shop the same quote payload returned 401 and no token. The old password hash is still in the code. We would replace it before real accounts.')
case('10','XML files and external resources',
'A small order document gave us a simple way to check the parser. It should return the item in the order. The harder question was whether it could read anything else while doing that. The lab records marked both resource restrictions as failed.',
'The parser supported external entities. An entity is a named value that the parser can replace with content from another source. The shop had a way to load that content from the file system, even though a simple order did not need this feature.',
'lib/xml.ts routes/fileUpload.ts',
'We removed the file system providers and disabled network access in the parser settings. We also rejected documents with entity or document type declarations, null bytes or more than 1 MiB of data. The parse call has a two-second time limit. The shop still returns 410 for the retired upload feature. When the parser runs and rejects a file, the response is 400.',
['The parser kept the item in a small XML order.','The parser rejected a document with a document type declaration.','The test checked the parser settings and confirmed that a file over the size limit was rejected.'],
'On the rebuilt shop a document with an external entity returned 400. We did not trace which files the process opened, and we did not measure memory with large documents.')
case('11','Open redirects',
'Two straightforward checks gave the expected result. The shop accepted a link on its list and rejected an unfamiliar one. T33 failed when we looked at the complete destination.',
'The shop looked for approved text inside a longer address. Finding that text did not guarantee that the complete address pointed to an approved page. This explained why the simple allowed and blocked examples passed, while the third test failed.',
'lib/insecurity.ts routes/redirect.ts',
'We used the URL parser to put each address into a standard form. For example, the same host name written in upper and lower case should lead to the same decision. We compared the whole result with a list of approved addresses. The handler returns the matching address from the list. It rejects extra credentials, query strings and fragments.',
['An address outside the list returned 406.','An approved project link returned 302 and the expected address.','Changing the case of the host name still gave the approved address. A different path was rejected.'],
'On the rebuilt shop the altered address returned 406. The tests still do not follow a second redirect from an approved site.')
case('12','Who can read a basket?',
'The screenshot on page 11 shows a basket that works for a guest. To check privacy we needed two buyers. If one buyer owns the basket, the second buyer should never see the items inside it.',
'The server used the basket ID to find the record. It did not always check the buyer’s ID in the same lookup. A basket number tells the server which record the customer wants, but it says nothing about who owns that record.',
'routes/basket.ts lib/insecurity.ts',
'We took the buyer’s ID from the signed-in session. The database now looks for a row that matches both the basket ID and the buyer’s ID. We chose the same empty 404 response for a missing basket and a basket belonging to someone else. That way, the response does not tell the second buyer whether the basket exists.',
['The first buyer received a basket with their own user ID.','The second buyer received 404 and no basket data.','An ID with no matching basket gave the same empty 404 response.'],
'On 18 December the guest path F01–F08 passed on the rebuilt client, including an anonymous basket total of 1.99. A second buyer’s basket returned 404.')
case('14','Who changed a product review?',
'T41 showed that the author could edit a review. T40 showed that someone else could edit it too. We also had no reliable way to tell whether a moderator had stepped in or why the message had changed.',
'The server relied too much on information sent by the browser. The update did not always check the author, and the saved review did not have enough information to explain who had edited it or why.',
'routes/createProductReviews.ts routes/updateProductReviews.ts routes/showProductReviews.ts',
'The server now gets the author from the session when it creates a review. The author can edit it. An administrator editing someone else’s review has to give a reason. The database changes one review and adds an entry to its history in the same update. That entry includes the actor, review ID, time and reason. Readers only see the public review.',
['The second buyer could not save an edit to the first buyer’s review.','The author changed the intended review.','Two moderator edits appeared in order. The public response left out the edit history.'],
'On the rebuilt shop a second buyer’s edit returned 403. The public response still omits the history, and the unit test checks that the record is written. We did not replay two edits at the same time.')
case('21','When search text becomes HTML',
'Searching for Apple Juice worked exactly as expected. The same page behaved differently when the search term included formatting. Figures 2 and 6 show why we kept the ordinary search test alongside the two checks for cross-site scripting (XSS).',
'The Angular page treated the search term as HTML. A script element was inserted and did not run. An img onerror handler and an svg animate onbegin handler did run in Chrome. After the textContent change, the same four probes created no elements and ran no code.',
'frontend/src/app/search-result/search-result.component.html frontend/src/app/search-result/search-result.component.ts',
'We used textContent for the search label. This tells the browser to display the value as text. We also removed the code that marked the search value and product descriptions as trusted HTML. The Angular build compiled the new template successfully.',
['A label with an ampersand kept all its characters.','We checked the text binding. A comparison containing a less-than sign produced no child elements.','The word “apple” stayed visible and unchanged.'],
'On the rebuilt shop in Chrome the four probes created no elements and ran no code. The earlier run had executed the onerror and onbegin handlers.')
case('27','Passwords and admin accounts',
'The shop accepted a weak password. It also supported a second sign-in step, but administrators could use the shop without setting it up. We treated that as a partial result because the extra check only protected people who had already enabled it.',
'Registration, password changes and password resets did not all follow the same rules on the server. An administrator could sign in using a password alone. Adding a warning to the form would still leave the server with the same problem.',
'lib/passwordPolicy.ts routes/changePassword.ts routes/2fa.ts server.ts',
'We put the project rules in one function. A password must have 12 to 40 characters, upper and lower case letters, a digit and a symbol. We also check for common weak terms. A password change uses a POST request, checks the current password and ends existing sessions. An administrator needs to set up and verify a one-time code before signing in.',
['A short password was rejected. The change handler made no write.','A generated password passed the rules. A separate test showed that the old session stopped working after the change.','An admin without setup could not sign in. An enrolled admin completed the extra step.'],
'On the rebuilt shop a weak password returned 400, and an administrator could not finish sign-in without the second factor. We did not test a lost phone.')
case('30','Can the server trust a token?',
'After login the shop gives the browser a JSON Web Token (JWT). The browser sends it with later requests. We needed to check who issued the token, which service it was meant for and how long it should work.',
'The server rejected a bad signature and checked the expiry time, but the checks for the issuer and the intended service were incomplete. This left a gap even when the signature was valid. A temporary token used during login also needed to be kept separate from a normal session.',
'lib/tokenPolicy.ts lib/insecurity.ts routes/currentUser.ts',
'We put the checks in tokenPolicy.ts. It only accepts RS256 signatures and checks the issuer, audience, purpose and time limits. An access token lasts up to six hours. A temporary one lasts five minutes. The server compares the user ID and role with the saved session. For an admin it also checks that the second login step was completed.',
['The verifier rejected a token signed with a different test key.','We checked the issued values and expiry. A separate library check rejected the wrong audience.','A valid token had the expected user ID and left out the secret used for one-time codes.'],
'On the rebuilt shop a token with the wrong issuer or audience returned 401. We did not run two servers or check that replacing a key ends every session.')
with (base/'student/traceability.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['case','requirement','goal','STRIDE','criterion','condition','baseline_csv','baseline_review','change','files','local_check','local_result','release','remaining_evidence']);w.writerows(trace)
head('09   /   CI and CD','Building the project from a clean copy','Nine Angular files were present on our computer but missing from the first commit. A clean checkout caught the difference before the compiler even started.')
body('We compared the project files with the official v20.2.0 release. Both copies had the same Git tree ID, which means the tracked files matched. We kept the 30 changed or added files in a folder called overlay. A Python script checks the file hashes before copying the changes into the shop.')
listing('Juice Shop v20.2.0   /   Git identifiers','Commit  '+up+'\nTree    299c108c28cd9783ec49ffa4c076956d084ef468')
sect('From checkout to test results')
flow([('Get the code','Project files and Juice Shop','The workflow selects the exact Juice Shop commit above so that the starting point stays the same.'),
('Check the files','Python and SHA-256','If a required file is missing or has unexpected contents, the script stops before copying anything.'),
('Build the shop','Node.js 24 and npm','The job installs the versions in the lockfiles and builds the TypeScript server and Angular client.'),
('Run the tests','26 automated checks','The test command returns an error if a check fails. The script also records the results in a log.'),
('Save the results','Logs and file hashes','The workflow asks GitHub to keep the available results for 14 days. This step requires a running job.')])
sect('Why the local copy hid the problem')
body('A rule in .gitignore skipped every folder called app. It left out nine Angular files that were still on a local computer. When we tried commit f42e45b locally, the file check stopped at the first missing file. We changed the rule to /app/ so it only skipped the folder at the project root. The next check found all 30 files.')
body('We automated continuous integration (CI). On 18 December GitHub Actions run 50339475840 built the patched image, promoted it only after a health check and restored the previous image in 3.25 seconds (pp. 26–27).')
head('09   /   Local tests','Repeating the build on a local computer','We built the server and the web interface twice, once with Node.js 24 and once with Node.js 25. We used the same application files and the same tests both times.')
table(['Runtime on macOS arm64','Server','Angular production','Checks','Skipped'],[('Node 24.24.0 · npm 11.21.3','Built','Built','26 / 26','0'),('Node 25.9.0 · npm 11.12.1','Built','Built','26 / 26','0')],[33,14,24,16,13],9.5,7)
sect('Why there are 26 tests')
body('We wrote one local check for each of the 24 security criteria. We added two more for situations that seemed easy to miss. One tested a product name with an apostrophe. The other checked whether a session still worked after the user changed their password.')
body('The tests call the compiled server functions with test accounts. Some database calls use a small SQLite database in memory. We used a MarsDB collection for reviews, the actual XML parser for documents and a simulated page for search. This made the tests easy to repeat, but they skip parts of a real browser request.')
txtlog=(base/'checks/node24/replay-tests.log').read_text().replace('✔ ','PASS  ').replace('ℹ ','').splitlines()
listing('Node 24   /   selected lines from the local test log','\n'.join([txtlog[i] for i in [0,5,11,15,21,25,-8,-6,-5,-3]]),8.8)
sect('Did both builds produce the same files?')
body('We compared the SHA-256 hashes of the server entry file and the main browser bundle. Both matched across the two runs. We only compared these two files. Angular also warned that it did not officially support Node 25, so we chose Node 24 for the workflow.')
listing('SHA-256   /   app.js and main.js','\n'.join(x.split()[0] for x in (base/'checks/node24/build.sha256').read_text().splitlines()))
body('The local verification script creates a temporary clean copy, builds both components and records the tests. Appendix B shows the hosted output and the matching build hashes.')
head('09   /   GitHub Actions','Running our tests on GitHub','We wanted to check that our project worked outside our local computer. We first tried to run the workflow in a private repository. GitHub stopped three jobs before starting a runner because of a billing or spending limit issue. We made the repository public and started the workflow again.')
sect('Run history')
hosted=json.loads((base/'hosted-50167295617/run.json').read_text())
table(['Run · link','Commit','Created · UTC','Result','Steps'],[(anchor(r['url'],str(r['databaseId'])),r['headSha'][:7],r['createdAt'][11:19],r['conclusion'].capitalize(),'0') for r in reversed(runs)]+[(anchor(hosted['url'],str(hosted['databaseId'])),hosted['headSha'][:7],hosted['createdAt'][11:19],'Success',str(len(hosted['jobs'][0]['steps'])))],[25,18,24,20,13],9.5,6)
body('The times are in UTC on 17 December 2026. The final job took 39 seconds and used Node.js 24.22.3.')
sect('What passed on the Ubuntu runner')
table(['Step','Result'],[
('Source and dependencies','All 30 files verified. Both dependency installs finished.'),
('Builds','TypeScript server and Angular production bundle compiled successfully.'),
('Automated checks','26 passed, 0 failed, 0 skipped.'),
('Evidence','GitHub saved the test log, source revision and build hashes.')],[30,70],9.7,6)
sect('Comparing the results')
body('We downloaded the artifact from '+anchor(hosted['url'],'run 50167295617')+'. Its revision matches 5d89c96. We compared both SHA-256 hashes with our local results and they matched. This increases our confidence that another machine can reproduce the build.')
note('What this result means','The CI job ran successfully on GitHub. It did not repeat every browser test. A later GitHub Actions run 50339475840 built the patched image, promoted it through a staging gate and rolled it back (pp. 26–27). We would still repeat the browser tests before a real release.')
def pair(title,names,caps,desc):
 global y
 head('09   /   GitHub Actions     •     Chrome captures',title,desc)
 top=y
 for i,(name,cap) in enumerate(zip(names,caps)):
  x=L+10+i*(U+12)/2;w=(U-12)/2-20
  path=base/'captures'/(name+'.png')
  iw,ih=ImageReader(str(path)).getSize()
  h=w*ih/iw
  c.drawImage(str(path),x,H-top-h,w,h)
  pass
  y=max(y,top+h+7+par(x,top+h+7,w,cap,9.4,12.5,'A',muted))
 y+=12
urls={'commits':repo+'/commits/main/','history':repo+'/actions','summary':hosted['url'],'job':hosted['url']+'/job/154705800841'}
pair('The commits behind the four runs',['commits','history'],['<b>Figure 7.</b> The main branch shows the change to the ignore rule in 3c55ba1. The last two commits added the local build script and updated its logging.','<b>Figure 8.</b> Three push events ended before checkout. We started the fourth run manually on the public repository.'],'The commit list and the Actions page answer different questions. The first records changes to the code. The second shows which changes triggered a workflow. The screenshots record the run history directly.')
body('The workflow only runs automatically on main when one of the paths listed in assurance.yml changes. The two commits that touched the local script and README did not match those paths. That is why five commits appear alongside four runs.')
pair('The successful build',['summary','job'],['<b>Figure 9.</b> Run 4 used commit 5d89c96. GitHub lists one artifact and a total duration of 43 seconds.','<b>Figure 10.</b> The verify job took 39 seconds. The check marks cover both builds, the regression tests and artifact upload.'],'GitHub created the run at 21:57:04 UTC. The job started four seconds later and finished at 21:57:47. The two clocks explain the different times in these screenshots.')
body('The warning concerns the Node runtime used by the artifact upload action. The upload succeeded. The test total comes from the saved CI output reproduced in Appendix B.')
listing('GitHub Actions   /   run 50167295617   /   test summary','    '.join(x.replace('ℹ ','') for x in (base/'hosted-50167295617/assurance-50167295617-1/controls.log').read_text().splitlines()[26:33] if any(v in x for v in ['tests ','pass ','fail ','skipped '])))
head('10   /   Production plan','How we would release the shop','We used a hypothetical store for this exercise. Juice Shop itself stays in the lab. The rollout figures below are targets we chose for a rehearsal. We have no production measurements.')
sect('Before real customers use the site')
body('On 18 December 2026 we tried that process on a private copy bound to 127.0.0.1. Traffic stayed on the official v20.2.0 image (sha256:8739101…) until the patched image (sha256:b82997…) passed its health check. Both report version 20.2.0; the image digest and a login-injection probe distinguished them. That probe returned a token only from the official image. An nginx image that answered HTTP 404 never received traffic. The roles below are still what we would require before customers.')
table(['Who','What we would ask them to check'],[
('Developer','Remove the training challenges, demo accounts and automatic database resets. Check the dependencies and build a single version for testing.'),
('Security reviewer','Review the scanner warnings and test the 24 security criteria against the running build. Check the server headers, file access and rules for requests from other sites.'),
('Account owner','Replace the old password hashes with salted Argon2id hashes. Set up a second factor and a recovery process for each administrator.'),
('Database owner','Keep review history across restarts. Match existing reviews to user IDs. Make sure a revoked session stops working on every server.'),
('Tester','Repeat the eight browser checks. Test account recovery, restore a backup and time how long it takes to return to a working version.')],[25,75],9.5,6)
sect('Keeping keys out of the code')
body('We would store the signing keys outside the repository and give each environment its own keys. To replace a pair, we would pause new requests, replace both keys together and end old sessions. Then we would check that users can sign in again.')
sect('Starting with a small group of users')
table(['Traffic','Minimum observation','What we would watch'],[('5%','15 minutes and 500 requests','Login, basket privacy and review history.'),('25%','30 minutes and 2,000 requests','Errors, response times and logout.'),('100%','60 minutes of extra monitoring','Alerts and the version running on each server.')],[15,37,48],9.4,6)
body('We chose these numbers for the project. In a synthetic lab proxy test, 200 requests per stage sent 9 to the candidate at 5%, 47 at 25% and 200 at 100%; keys were synthetic, not customers. The observation times remain targets.')
head('10   /   Maintenance','What we would do after release','We would compare the new version with the last 24 hours of normal traffic. The numbers below are proposed alert settings. We have no production data to say how often these alerts would go off.')
table(['Problem','When we would act','First step'],[
('Privacy or access','One confirmed case of a buyer reading someone else’s data, an unauthorized edit or a missing moderator record.','Stop the release, limit access to the feature and keep the relevant logs.'),
('Server errors','Over 1% of requests return a 5xx error for five minutes.','Pause the release and compare the two versions.'),
('Slow pages','For ten minutes, the 95th percentile of response time is over twice its usual value.','Check which requests slowed down and move users back if the issue continues.'),
('Failed logins','At least 20 rejections in ten minutes and three times the usual rate.','Check if a change to login caused the failures.')],[21,43,36],9.4,6)
sect('Example of a rollback')
body('We ran this rollback drill locally and in GitHub Actions run 50339475840. That job rebuilt the patched image (digest sha256:1bc7c44…). We stopped the official v20.2.0 container and killed the live one; after two failed health checks a watchdog started the saved container and restored traffic.')
body('The gateway then returned 20.2.0 from the official image (sha256:8739101…). Kill to response: 3.25 s on GitHub, 3.31 s locally. The releases used separate data volumes. Both images report 20.2.0, so we used the login probe and image digest; the menu could not distinguish them.')
body('If a customer saw another person’s basket, we would still stop the rollout, keep the request ID and build version, and check that the last safe version matches the database before switching back. The targets remain 10 minutes to acknowledge an incident, one hour to restore service and at most 15 minutes of lost writes. Both timings come from this lab exercise with an already initialized container.')
body('A separate trial recreated the previous container with docker run after the kill and reached the gateway in 2.62 seconds. The gateway response also names the image digest in the X-Staging-Digest header. None of these times is a production measurement.')
sect('Regular checks')
table(['When','Task'],[('Daily','Check backups, uptime and missing logs.'),('Weekly','Review security updates and assign urgent fixes.'),('Monthly','Review account permissions and remove access that is no longer needed.'),('Quarterly','Practice a restore, replace test keys and review changes to the threat model.')],[20,80],9.3,5)
head('11   /   Conclusion','What we learned from the tests','The basket tests gave us a clear result. The owner received the basket. Both a second buyer and a request for a missing basket received an empty 404 response. Appendices A and B show the corresponding test IDs and results.')
sect('Results')
table(['Part of the project','Result','How we interpret it'],[
('Shopping as a guest','8 of 8 steps passed in each run.','The same customer actions worked twice. They did not cover private account data.'),
('Security checks before changes','13 of 24 passed. The other 11 included two partial results.','We counted a check as passed only when the whole requirement was met.'),
('Changes to the code','30 files in the patch.','The project rebuilt from a clean copy using the recorded file hashes.'),
('Local tests','26 of 26 passed on both Node versions.','The checks covered specific functions and rules. Some used simulated requests.'),
('GitHub Actions','26 of 26 passed.','The Ubuntu runner reproduced the build and saved evidence.'),
('Production','Isolated staging drill, 18 Dec.','Promotion and rollback ran locally. No customers used the shop.')],[27,31,42],9.7,7)
sect('The next test we would run')
body('We ran F01–F08 on the rebuilt client on 18 December. All eight passed. The anonymous basket still showed one item and a total of 1.99, the same total as the two earlier runs.')
body('The same running build repeated the eight cases: 28 checks passed and none failed. Login injection returned 401, XML with an external entity returned 400, and the search handlers that had executed in Chrome no longer did. One moderation-history check stayed partial because the public response hides the audit record on purpose. The record is still written, and the unit test checks its shape.')
body('<b>Release decision.</b> We keep this build in the lab. GitHub can build and test it on a second machine. The rebuilt shop passed the guest path and the eight running-shop cases. Staging promotion and rollback are on pages 26–27. No customer traffic used the shop.')
head('12   /   References and evidence','Project references and evidence index','The following references identify the application, the project revision and the technical guidance used in the report. The appendices contain the records used to support the results.')
sect('Project identifiers')
body('<b>Application.</b> OWASP Juice Shop v20.2.0. The upstream commit and tree identifier are reproduced on page 21.')
body('<b>Project.</b> JoraXD/juice-shop-sdlc. Verification used revision 5d89c965fe2f015abded8e40c294bb1ecdff150d, GitHub Actions run 50167295617 (17 December 2026). Staging CD used revision 4b19f85f60708226ecf88ba0aad177f19cc62cfd, run 50339475840 (18 December 2026).')
sect('Technical references')
body('OWASP Cheat Sheet Series. SQL Injection Prevention Cheat Sheet. Guidance on separating database queries from input values.')
body('Angular documentation. Security. Guidance on template binding and interpreting HTML.')
body('IETF RFC 8725. JSON Web Token Best Current Practices. Guidance on signature algorithms, the intended recipient and token validation.')
sect('Evidence included in the report')
table(['Page(s)','Evidence','Contents'],[
 ('6–7','Static and dynamic analysis','Selected saved scanner output and review of findings.'),
 ('10–12','Browser captures','Catalogue, product details, basket, navigation and search rendering.'),
 ('13–20','Remediation and checks','Cause, source excerpt, expected behavior, observed result and remaining work.'),
 ('24–25','GitHub captures','Commit history, run history, successful job and test summary.'),
 ('30','Appendix A','All 24 baseline verdicts and the three regression outcomes.'),
 ('31','Appendix B','All 26 hosted test outcomes and matching build hashes.'),
 ('32','Appendix C','Scanner metadata and selected recorded observations.'),
 ('33','Appendix D','Both browser runs, timestamps and script checks.')],[16,30,54],9.5,6)
note('Evidence limits','The baseline verdicts are recorded observations. Request and response excerpts are in the evidence supplement. The scan records and browser screenshots are from before the changes. The regression results come from the rebuilt code.')
head('APPENDIX A   /   Security test records','Traceability and regression results','Each test belongs to the correspondingly numbered security requirement (SR) on page 3. The baseline verdict reflects the running-shop lab record. The three columns on the right refer to automated regression checks of the changed code.')
idx=list(csv.DictReader((base/'proof/test-index.csv').open()))
rows=[]
for r in idx:
 before='Pass' if r['before']=='Pass' else 'Fail'
 if r['criterion'] in ('T81','T89'):before='Partial'
 rows.append((r['case'].replace('V','SR-'),r['criterion'],before,'Pass','Pass','Pass'))
table(['Requirement','Test','Baseline','Node 24','Node 25','GitHub'],rows,[19,15,21,15,15,15],9.1,3)
body('Baseline: 13 passed and 11 did not fully meet the requirement, including two partial results. The two additional regression tests are included in Appendix B. All 26 passed in each of the three runs.')
body('The columns on the right are the automated checks. On 18 December the rebuilt running shop repeated the same eight cases: 28 checks passed and none failed. The guest path on that build passed 8 of 8.')
head('APPENDIX B   /   CI evidence','Hosted regression output','GitHub Actions run 50167295617, revision 5d89c96. The following lines reproduce the hosted test output. The check marks are rendered as PASS for readability.')
hostlog=(base/'hosted-50167295617/assurance-50167295617-1/controls.log').read_text().replace('✔ ','PASS ').replace('ℹ ','').splitlines()
listing('All 26 hosted checks and test summary','\n'.join(hostlog),8.6)
sect('Build identity')
body('The two SHA-256 values below were identical in the local Node 24, local Node 25 and hosted evidence records. They identify the server entry point and the main browser bundle.')
listing('Server and browser SHA-256 (in that order)','\n'.join(x.split()[0] for x in (base/'checks/node24/build.sha256').read_text().splitlines()),8.9)
head('APPENDIX C   /   Scanner records','Static and dynamic scan evidence','The results below were recorded in the local training environment before the code changes. They are reproduced as selected records and aggregate counts. No post-change scanner run is available.')
sect('Semgrep 1.176.0')
s=json.loads((base/'checks/semgrep-summary.json').read_text())
table(['Recorded field','Value'],[('Scanned paths',str(s['paths_scanned'])),('Matches',str(s['results'])),('Distinct rules',str(s['unique_rules']))]+[(k,str(v)) for k,v in s['diagnostics'].items()],[68,32],9.5,5)
body('Scan A on page 6 reproduces selected result entries. The repeated rule matches for the same source location were reviewed together. The diagnostics limit the scan coverage.')
sect('Nikto 2.6.1')
table(['Line in saved output','Recorded observation'],[('4','Root response allowed all origins.'),('8','Permissions-Policy header reported missing.'),('9','Referrer-Policy header reported missing.'),('10','Strict-Transport-Security header reported missing.'),('11','Content-Security-Policy header reported missing.')],[30,70],9.5,5)
body('Scan B on page 7 reproduces the selected lines. The lab notes also recorded directory listings. These findings still require validation on a release candidate.')
sect('Record identity')
listing('SHA-256 of the Semgrep and Nikto source records (in that order)','\n'.join(x.split()[-1] for x in (base/'proof/scanner-sources.txt').read_text().splitlines()[1:]),8.8)
head('APPENDIX D   /   Browser records','Two local browser runs','Both runs used Playwright 1.62.1 and Chrome 158.0.8127.108 on 16 December 2026. The timestamps below are UTC. The actual recorded values matched the expected values.')
import zipfile
with zipfile.ZipFile(base/'source-archive.zip') as z:
 ui=[json.loads(z.read('screenshots/'+k+'/ui.json')) for k in ('A','B')]
rows=[]
for a,b in zip(ui[0]['results'],ui[1]['results']):
 assert a['id']==b['id'] and a['observed']==b['observed']
 rows.append((a['id'],a['observed'].replace('|',' / '),a['time'][11:23],b['time'][11:23]))
table(['Test','Observed in both runs','Run A (UTC)','Run B (UTC)'],rows,[11,49,20,20],9.6,6)
sect('JavaScript syntax checks')
table(['Component','Bytes in run B','Exit A','Exit B'],[(b['file'].lstrip('/'),str(b['bytes']),str(a['exit']),str(b['exit'])) for a,b in zip(ui[0]['syntax'],ui[1]['syntax'])],[40,30,15,15],9.7,6)
body('Figures 1–5 on pages 10–12 show the selected browser views from run B. Figure 6 records the separate search formatting observation. The browser checks were performed before remediation.')
finish();c.save()
print(ends)
