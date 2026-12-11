// Tests the parts that don't need Illustrator: host JSON plumbing, font finder, zip writer.
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
global.nfs=fs;global.npath=path;global.nos=os;global.nreq=require;global.CEP=false;global.REPO='';global.VERSION='0';global.BRANCH='main';
global.DOC={none:true};global.S={opt:{}};global.busy=false;
const html=fs.readFileSync(path.join(__dirname,'..','src','index.src.html'),'utf8');
const src=html.slice(html.indexOf('/* fonts: find installed font files'),html.indexOf('/* overlays */'));
(0,eval)(src.replace(/^(const|let) /gm,'var '));
// 1 host.jsx: JSON + dispatcher with a fake Illustrator
global.app={documents:{length:0},version:'30.0'};global.$={os:'Macintosh OS 15'};
(0,eval)(fs.readFileSync(path.join(__dirname,'..','com.lab.print','host','host.jsx'),'utf8').replace('var LABPRINT','globalThis.LABPRINT'));
console.log('ping   ',LABPRINT.run('ping',null));
console.log('nodoc  ',LABPRINT.run('getDoc','{"thumbDir":"/tmp/x"}'));
console.log('export ',LABPRINT.run('exportBegin','{"folder":"ทดสอบ \\"q\\""}'));
console.log('bad    ',LABPRINT.run('nope',null));
// 2 fonts
const dirs=['/usr/share/fonts'];
const sample=cp.execSync("fc-list : postscriptname file | head -400",{encoding:'utf8'}).trim().split('\n').map(l=>{const m=l.match(/^(.*?):\s*postscriptname=(.*)$/);return m&&{file:m[1],ps:m[2]}}).filter(Boolean);
const pick=[sample[0],sample[Math.floor(sample.length/2)],sample[sample.length-1]];
const dest=fs.mkdtempSync(path.join(os.tmpdir(),'lpf-'));
const r=copyFonts(pick.map(p=>p.ps).concat(['NotInstalled-Bold']),path.join(dest,'Fonts'),dirs);
console.log('fonts  ',JSON.stringify(r),fs.readdirSync(path.join(dest,'Fonts')));
console.log('expect ',pick.map(p=>path.basename(p.file)));
// 3 zip
const job=path.join(dest,'LAB_ทดสอบ_261211');fs.mkdirSync(job);fs.mkdirSync(path.join(job,'preview'));
fs.writeFileSync(path.join(job,'00_ใบสั่งพิมพ์.pdf'),'hello pdf');fs.writeFileSync(path.join(job,'preview','01_แบบ.jpg'),Buffer.alloc(70000,7));
console.log('zip    ',zipFolder(job,job+'.zip'),'files');
console.log(cp.execSync('python3 -c "import zipfile,sys;z=zipfile.ZipFile(sys.argv[1]);print(z.testzip(),z.namelist())" "'+job+'.zip"',{encoding:'utf8'}).trim());
