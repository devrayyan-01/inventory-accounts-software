const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');

test('company filters are fixed to the site while useful filters stay native',async()=>{
  class QueryReport {
    get_menu_items(){return [];}
    refresh(){}
    setup_filters(){this.received=this.report_settings.filters;}
  }
  const frappe={boot:{distribution_navigation:{},distribution_current_company:'Company A'},views:{QueryReport},require:()=>Promise.resolve()};
  vm.runInNewContext(fs.readFileSync('apps/distribution_suite/distribution_suite/public/js/simple_reports.bundle.js','utf8'),{frappe,__:s=>s});
  await new Promise(resolve=>setImmediate(resolve));
  const report=new QueryReport();report.report_name='General Ledger';
  const date={fieldname:'from_date',default:'2026-01-01'};
  report.report_settings={filters:[{fieldname:'company',default:'Company B'},{fieldname:'accumulated_in_group_company',default:1},date]};
  report.setup_filters();
  assert.equal(report.received[0].default,'Company A');
  assert.equal(report.received[0].hidden,1);
  assert.equal(report.received[0].read_only,1);
  assert.equal(report.received[1].default,0);
  assert.equal(report.received[1].hidden,1);
  assert.equal(report.received[2],date);
});

test('pending refresh cannot use the previous report filters during navigation',async()=>{
  let reads=0;
  class QueryReport {
    get_menu_items(){return [];}
    refresh(){reads++;return Promise.resolve();}
    setup_filters(){this.refresh();}
  }
  const frappe={boot:{distribution_navigation:{}},views:{QueryReport},require:()=>Promise.resolve()};
  vm.runInNewContext(fs.readFileSync('apps/distribution_suite/distribution_suite/public/js/simple_reports.bundle.js','utf8'),{frappe,__:s=>s});
  await new Promise(resolve=>setImmediate(resolve));
  const report=new QueryReport();report.report_name='Accounts Payable';
  report.setup_filters();assert.equal(reads,0,'filter setup must not issue an incomplete read');
  await report.refresh();assert.equal(reads,1);
  report.report_name='Trial Balance';
  await report.refresh();assert.equal(reads,1,'old pending refresh must not run the new report');
  report.setup_filters();report._no_refresh=true;
  await report.refresh();assert.equal(reads,1,'route filters are still being applied');
  report._no_refresh=false;
  await report.refresh();assert.equal(reads,2,'native final refresh still runs');
});
