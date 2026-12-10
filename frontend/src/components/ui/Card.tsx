import type { HTMLAttributes, ReactNode } from "react";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
}

export function Card({ children, className = "", ...props }: CardProps) {
  return (
    <section className={`min-w-0 rounded-xl border border-line bg-white ${className}`} {...props}>
      {children}
    </section>
  );
}
