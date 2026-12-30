// Optional Node Playwright bridge when Python Playwright is unavailable.
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
  const {chromium}=require('playwright');
  const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
  const browser=await chromium.launch({headless:true,...(process.env.LULU_BROWSER_EXECUTABLE?{executablePath:process.env.LULU_BROWSER_EXECUTABLE}:{})});
  const checks=[],errors=[];
  try {
    for(const width of [360,768,1200]){
      const page=await browser.newPage({viewport:{width,height:900}});
      for(const doc of input.docs){
        await page.goto(pathToFileURL(doc).href);
        for(const zoom of [100,200]){
          if(zoom===200)await page.addStyleTag({content:'html {font-size:200% !important}'});
          const measured=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));
          const check={document:path.relative(input.root,doc),width,zoom,...measured};checks.push(check);
          if(measured.scroll>measured.width+2)errors.push(check);
        }
      }
      await page.close();
    }
  }finally{await browser.close();}
  process.stdout.write(JSON.stringify({status:errors.length?'FAIL':'PASS',checks,errors,visual_inspection:'REQUIRED',scope:'Automated overflow checks; not human visual review'}));
})().catch(error=>{process.stdout.write(JSON.stringify({status:'NOT_AVAILABLE',reason:String(error)}));process.exitCode=2;});
