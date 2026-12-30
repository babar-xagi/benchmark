// Minimal DOM fixture for testing the actual offline dashboard logic without a network.
const fs = require("node:fs"), vm = require("node:vm"), assert=require("node:assert/strict");
const page=fs.readFileSync((process.argv[2]||"results")+"/report.html","utf8");
class Element {
    children=[]; value="";
    append(...items){this.children.push(...items)}
    replaceChildren(){this.children=[]}
    scrollIntoView(){}
    querySelector(){return null}
}
const ids={}, document={createElement:()=>new Element(),getElementById:id=>ids[id]??=new Element()};
const ctx={document,Option:class {constructor(name,value){this.name=name;this.value=value}}};
vm.createContext(ctx);
vm.runInContext(page.split("<script>")[1].split("</script>")[0],ctx);
const get=s=>vm.runInContext(s,ctx);
const n=get("cases.length");
assert.equal(ids.rows.children.length,n);
for(const button of ids.categories.children){
    button.onclick();
    assert.ok(ids.rows.children.length);
    for(const detail of ids.rows.children){
        detail.open=true;detail.ontoggle();
        assert.ok(detail.children[0].innerHTML.includes("<table>"));
    }
}
ids.clear.onclick();
for(const option of ids.metric.children){
    ids.metric.value=option.value;ids.metric.onchange();
    assert.equal(ids.rows.children.length,n);
    for(const el of ids.rows.children)assert.doesNotMatch(el.innerHTML,/NaN|undefined|Infinity/);
}
ids.search.value="TCP loopback";ids.search.oninput();
assert.ok(ids.rows.children.length>0);
ids.clear.onclick();
for(const sort of ["gap","zig","blood"]){ids.sort.value=sort;ids.sort.onchange()}
ids.lead.value="Zig";ids.lead.onchange();
assert.equal(ids.rows.children.length,get('cases.filter(c=>c.winner==="Zig").length'));
console.log("Dashboard logic passed:",n,"cases,",ids.categories.children.length,"categories,",ids.metric.children.length,"metrics.");
