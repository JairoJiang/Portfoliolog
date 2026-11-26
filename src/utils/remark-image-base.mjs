export default function imageBase({base='/'}={}) {
 const prefix=base.replace(/\/$/,'');
 return tree=>{
  function visit(node){
   if(node.type==='image'&&typeof node.url==='string'&&node.url.startsWith('/images/'))node.url=prefix+node.url;
   if(node.children)node.children.forEach(visit);
  }
  visit(tree);
 };
}
