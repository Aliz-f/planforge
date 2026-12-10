import {Link,useLocation} from "react-router";
import type {KeyboardEventHandler} from "react";
import {X} from "lucide-react";
import {settingsActive} from "../../app/routeIdentity.mjs";
export function Sidebar({open,desktop,onClose,onNavigate,onKeyDown,preview=false}:{open:boolean;desktop:boolean;onClose:()=>void;onNavigate:()=>void;onKeyDown:KeyboardEventHandler<HTMLElement>;preview?:boolean}){
  const location=useLocation(),settings=settingsActive(location.pathname);
  const links=[{label:"Dashboard",to:"/",active:!settings},{label:"Settings & help",to:"/settings",active:settings}];
  return <aside id="workspace-navigation" inert={!desktop&&!open} role={open?"dialog":undefined} aria-modal={open?true:undefined} aria-label="Workspace navigation" onKeyDown={onKeyDown} className={`fixed inset-y-0 left-0 z-50 flex w-[232px] flex-col overflow-y-auto bg-sidebar p-4 text-white lg:visible lg:translate-x-0 ${open?"visible translate-x-0":"invisible -translate-x-full"}`}>
    {open&&<button id="close-workspace-navigation" type="button" className="mb-2 self-end rounded p-2 focus-visible:ring-2 focus-visible:ring-focus lg:hidden" aria-label="Close navigation" onClick={onClose}><X size={20} aria-hidden="true"/></button>}
    <div className="pb-5"><div className="text-[21px] font-bold leading-[1.35]">PLANFORGE</div><div className="mt-0.5 text-[11px] text-sidebar-muted">AI engineering workspace</div></div>
    <nav aria-label="PlanForge sections" className="space-y-1">{links.map(link=><Link key={link.to} to={link.to} onClick={onNavigate} aria-current={link.active?"page":undefined} className={"flex min-h-10 items-center rounded-lg px-2.5 text-[13px] "+(link.active?"bg-sidebar-panel font-semibold text-white":"font-medium text-sidebar-text hover:bg-white/5")}><span aria-hidden="true" className={"mr-2.5 h-[18px] w-[3px] rounded-sm "+(link.active?"bg-sidebar-accent":"bg-transparent")}/>{link.label}</Link>)}</nav>
    <div className="mt-auto pt-6"><div className="text-[10px] font-semibold text-sidebar-muted">LOCAL WORKSPACE</div><p className="mt-2 text-[11px] text-sidebar-muted">{preview?"Synthetic preview only":"Private data · no auto-save"}</p></div>
  </aside>;
}
