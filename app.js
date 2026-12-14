const endpointEl = document.getElementById("endpoint");
let mcpUrl = "";
fetch("/api/config").then(r=>r.json()).then(data=>{
  mcpUrl = data.mcp_endpoint;
  endpointEl.textContent = mcpUrl;
}).catch(()=>endpointEl.textContent="/mcp");

document.getElementById("copyEndpoint").addEventListener("click", async ()=>{
  try {
    await navigator.clipboard.writeText(new URL(mcpUrl, location.origin).href);
    document.getElementById("copyEndpoint").textContent="Copied";
  } catch { document.getElementById("copyEndpoint").textContent="Copy failed"; }
});

const form = document.getElementById("videoForm");
const result = document.getElementById("jobResult");
form.addEventListener("submit", async e=>{
  e.preventDefault();
  result.classList.remove("hidden");
  result.textContent="Creating your storyboard…";
  const payload={
    idea:document.getElementById("idea").value,
    style:document.getElementById("style").value,
    language:document.getElementById("language").value,
    duration_seconds:Number(document.getElementById("duration").value)
  };
  try{
    const response=await fetch("/api/video/jobs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    const job=await response.json();
    if(!response.ok) throw new Error(job.detail || "Could not create job");
    result.textContent="Job queued. Checking progress…";
    const timer=setInterval(async()=>{
      try{
        const state=await fetch(job.status_url).then(r=>r.json());
        result.textContent=`Status: ${state.status} · ${state.progress}%`;
        if(state.status==="completed"){
          clearInterval(timer);
          result.innerHTML=`<b>Your storyboard video is ready.</b><br><a href="${state.video_url}" target="_blank" rel="noreferrer">Open MP4 video ↗</a>`;
        }else if(state.status==="failed"){
          clearInterval(timer); result.textContent="Render failed: "+state.error;
        }
      }catch(err){clearInterval(timer);result.textContent=err.message;}
    },1800);
  }catch(err){result.textContent="Error: "+err.message;}
});
