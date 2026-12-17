// node filigrane/make_png.js <opacite> <sortie.png>
const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+path.resolve(__dirname,'filigrane.html')+'?a='+(process.argv[2]||'0.05'));
await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
await p.screenshot({path:process.argv[3]||'filigrane.png',omitBackground:true});await b.close();})();
