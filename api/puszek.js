const {handle}=require("./_puszek-core");
module.exports=async(req,res)=>{
 if(req.method!=="POST"){res.status(405).json({error:"method"});return}
 let body=req.body;
 if(typeof body==="string"){try{body=JSON.parse(body)}catch(e){body={}}}
 const ip=(req.headers["x-forwarded-for"]||"").split(",")[0].trim()||req.socket?.remoteAddress;
 const out=await handle(body||{},{ip});
 res.status(out.status).json(out.json);
};
