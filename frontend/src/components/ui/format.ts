export function compactIdentity(value:string|null|undefined):string{
  return !value?"Unavailable":value.length<=16?value:value.slice(0,8)+"…"+value.slice(-6);
}
export function displayDate(value:string|null|undefined,zone?:string):string{
  if(!value||!/(?:Z|[+-]\d{2}:\d{2})$/i.test(value))return "Timestamp unavailable";
  const d=new Date(value);if(!Number.isFinite(d.getTime()))return "Timestamp unavailable";
  const options=zone?{timeZone:zone}:{};
  const day=new Intl.DateTimeFormat("en-GB",{day:"numeric",month:"short",year:"numeric",...options}).format(d);
  const time=new Intl.DateTimeFormat("en-GB",{hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23",timeZoneName:"short",...options}).format(d);
  return day+" · "+time;
}
export function displayDuration(ms:unknown):string{
  if(typeof ms!=="number"||!Number.isFinite(ms)||ms<0)return "Unavailable";
  if(ms<1000)return ms.toLocaleString("en-US",{maximumFractionDigits:2})+" ms";
  if(ms<60000)return (ms/1000).toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2})+" s";
  const seconds=Math.floor(ms/1000);return Math.floor(seconds/60)+" min "+seconds%60+" s";
}
export function displayStatus(value:string|null|undefined):string{
  if(!value)return "Unavailable";
  const words=value.replace(/_/g," ");return words.charAt(0).toUpperCase()+words.slice(1);
}
