document.getElementById("theme")?.addEventListener("click",()=>{document.body.classList.toggle("dark");localStorage.theme=document.body.classList.contains("dark")?"dark":"light"});
if(localStorage.theme==="dark")document.body.classList.add("dark");
document.querySelectorAll("[data-filter]").forEach(button=>button.addEventListener("click",()=>{const filter=button.dataset.filter;document.querySelectorAll(".project").forEach(p=>p.hidden=filter!=="all"&&!p.dataset.category.includes(filter))}));
