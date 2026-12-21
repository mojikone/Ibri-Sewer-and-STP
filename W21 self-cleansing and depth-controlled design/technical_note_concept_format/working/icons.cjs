const l=require('lucide'),fs=require('fs'),sharp=require('sharp');
(async()=>{for(const [i,key] of ['DraftingCompass','Droplets','Split','ClipboardCheck','MapPinned'].entries()){
const svg='<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'+l[key].map(([n,a])=>'<'+n+' '+Object.entries(a).map(([k,v])=>k+'="'+v+'"').join(' ')+'/>').join('')+'</svg>';
fs.writeFileSync('working/icon'+i+'.svg',svg);await sharp(Buffer.from(svg)).png().toFile('working/icon'+i+'.png')
}})()
