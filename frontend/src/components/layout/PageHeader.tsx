export function PageHeader({
  crumb,
  title,
  description,
}: {
  crumb?: string;
  title: string;
  description: string;
}) {
  return (
    <>
      {crumb&&<div className="flex h-7 items-center justify-between text-xs font-medium text-slate">
        <span>Workspace&nbsp;&nbsp;/&nbsp;&nbsp;{crumb}</span>
        
      </div>}
      <header className={crumb?"mt-3":""}>
        <h1 className="text-[30px] font-bold leading-[1.35] text-ink">{title}</h1>
        <p className="mt-1 text-[13px] text-slate">{description}</p>
      </header>
    </>
  );
}
