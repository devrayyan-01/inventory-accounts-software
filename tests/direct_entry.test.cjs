const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path='apps/distribution_suite/distribution_suite/public/js/direct_entry.bundle.js';

function setup(profile=true,target='/desk/distribution-dashboard/dashboard-view/Accounts') {
  const shown=[],routed=[];
  const pageview={show(name){shown.push(name);return 'native';}};
  const frappe={
    boot: profile ? {distribution_navigation:{},home_shell:'Distribution Dashboard'} : {},
    views:{pageview},route_flags:{},
    app:{sidebar:{module_landing_route(shell){assert.equal(shell,'Distribution Dashboard');return target;}}},
    set_route(route){routed.push(route);return 'redirect';}
  };
  assert.ok(fs.existsSync(path),'Direct-entry routing missing');
  vm.runInNewContext(fs.readFileSync(path,'utf8'),{frappe});
  return {frappe,shown,routed};
}

test('root and explicit launcher enter the permitted home without starting a launcher load',()=>{
  const {frappe,shown,routed}=setup();
  for(const name of ['',undefined,'desktop']) assert.equal(frappe.views.pageview.show(name),'redirect');
  assert.equal(shown.length,0);
  assert.equal(routed.length,3);
  assert.equal(frappe.route_flags.replace_route,true);
});
test('deep links keep native page loading',()=>{
  const {frappe,shown,routed}=setup();
  assert.equal(frappe.views.pageview.show('dashboard-view'),'native');
  assert.deepEqual(shown,['dashboard-view']);
  assert.equal(routed.length,0);
});
test('incomplete setup and users without a permitted landing retain native handling',()=>{
  for(const args of [[false],[true,null]]) {
    const {frappe,shown,routed}=setup(...args);
    frappe.views.pageview.show('desktop');
    assert.deepEqual(shown,['desktop']);assert.equal(routed.length,0);
  }
});
