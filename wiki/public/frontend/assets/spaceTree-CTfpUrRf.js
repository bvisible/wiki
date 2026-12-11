const u=Symbol("spaceTree");function c(t,e,a){const r=e.isGroup?t.firstPage(e.docKey):e.documentName;if(r)return{name:"SpacePage",params:{spaceId:a,pageId:r}};if(!e.isGroup)return{name:"DraftChangeRequest",params:{spaceId:a,docKey:e.docKey}}}export{u as S,c};
//# sourceMappingURL=spaceTree-CTfpUrRf.js.map
