(function(){
  var d=document.documentElement;
  try{
    if(window.history&&"scrollRestoration" in window.history) window.history.scrollRestoration="manual";
    var p=String(location.pathname||"/").replace(/\/index\.html?$/i,"/").replace(/\/+$/,"");
    if(!p)p="/";
    var k="lillah:scroll:"+p+(location.search||"")+(location.hash&&location.hash!=="#"?location.hash:"");
    var y=null; try{y=sessionStorage.getItem(k)}catch(e){}
    if(y&&parseInt(y,10)>0){d.classList.add("ll-scroll-pending"); setTimeout(function(){d.classList.remove("ll-scroll-pending")},420);}
  }catch(e){}
  try{
    var LS=function(k){try{return localStorage.getItem("lillah:"+k)}catch(e){return null}};
    var TZ={makkah:"Asia/Riyadh",madinah:"Asia/Riyadh",riyadh:"Asia/Riyadh",jeddah:"Asia/Riyadh",dammam:"Asia/Riyadh",abha:"Asia/Riyadh",cairo:"Africa/Cairo",alexandria:"Africa/Cairo",khartoum:"Africa/Khartoum",dubai:"Asia/Dubai",abudhabi:"Asia/Dubai",doha:"Asia/Qatar",kuwait:"Asia/Kuwait",manama:"Asia/Bahrain",muscat:"Asia/Muscat",sanaa:"Asia/Aden",amman:"Asia/Amman",quds:"Asia/Jerusalem",gaza:"Asia/Gaza",beirut:"Asia/Beirut",damascus:"Asia/Damascus",baghdad:"Asia/Baghdad",tunis:"Africa/Tunis",algiers:"Africa/Algiers",rabat:"Africa/Casablanca",tripoli:"Africa/Tripoli",istanbul:"Europe/Istanbul",london:"Europe/London",paris:"Europe/Paris",berlin:"Europe/Berlin",newyork:"America/New_York",toronto:"America/Toronto",kualalumpur:"Asia/Kuala_Lumpur",jakarta:"Asia/Jakarta",islamabad:"Asia/Karachi",delhi:"Asia/Kolkata"};
    var autoDark=function(){var city="makkah",raw=LS("city");if(raw){try{var p=JSON.parse(raw);if(typeof p==="string"&&p)city=p;else if(p&&p.id)city=p.id}catch(e){}}var st=null;try{st=JSON.parse(LS("prayer:"+city)||"null")}catch(e){}var tz=(st&&st.tz)||TZ[city]||"Asia/Riyadh";var now=Date.now(),today="",nowMin=0;try{var parts=new Intl.DateTimeFormat("en-CA",{timeZone:tz,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).formatToParts(new Date(now));var o={};for(var i=0;i<parts.length;i++)if(parts[i].type!=="literal")o[parts[i].type]=parts[i].value;today=o.year+"-"+o.month+"-"+o.day;nowMin=Number(o.hour)*60+Number(o.minute)}catch(e){var dt=new Date();nowMin=dt.getHours()*60+dt.getMinutes();today=dt.getFullYear()+"-"+dt.getMonth()+"-"+dt.getDate()}if(st&&st.entries&&st.entries.length){var sr=0,mg=0,lsr=0,lmg=0;for(var j=0;j<st.entries.length;j++){var e=st.entries[j];if(!e||!e.at)continue;if(e.key==="Sunrise"){lsr=Number(e.at);if(e.day===today)sr=Number(e.at)}else if(e.key==="Maghrib"){lmg=Number(e.at);if(e.day===today)mg=Number(e.at)}}if(sr&&mg)return !(now>=sr&&now<mg);if(lsr&&lmg){try{var f2=new Intl.DateTimeFormat("en-GB",{timeZone:tz,hour:"2-digit",minute:"2-digit",hourCycle:"h23"});var a=f2.format(new Date(lsr)).split(":"),b=f2.format(new Date(lmg)).split(":");var s2=Number(a[0])*60+Number(a[1]),m2=Number(b[0])*60+Number(b[1]);return !(nowMin>=s2&&nowMin<m2)}catch(e){}}}return !!(window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches)};
    var apply=function(){var t=LS("theme")||"auto";var dark=t==="dark"||(t==="auto"&&autoDark());d.setAttribute("data-lillah-theme",dark?"dark":"light")};
    window.__lillahApplyTheme=apply;apply();
    try{setInterval(apply,60000)}catch(e){}
    try{document.addEventListener("visibilitychange",function(){if(!document.hidden)apply()})}catch(e){}
    var f=LS("fs");d.setAttribute("data-lillah-fs",f==="s"||f==="l"?f:"m");
  }catch(e){d.setAttribute("data-lillah-theme","light");d.setAttribute("data-lillah-fs","m");}
})();
