import type { ReactNode } from 'react';
import { label } from '../utils/format';
export function StatusBadge({ value }: {
    value: string | null;
}) { return <span className={'badge ' + (value === 'RUNNING' || value === 'EXECUTED' ? 'positive' : value === 'FAILED' || value === 'REJECTED' ? 'negative' : '')}>{label(value)}</span>; }
export function MetricCard({ title, value, note }: {
    title: string;
    value: string;
    note?: string;
}) { return <article className="metric"><p>{title}</p><strong>{value}</strong>{note && <small>{note}</small>}</article>; }
export function EmptyState({ children }: {
    children: ReactNode;
}) { return <div className="empty" role="status">{children}</div>; }
export function ErrorNotice({ children }: {
    children: ReactNode;
}) { return <div role="alert" className="notice">{children}</div>; }
export function Panel({ title, children, aside }: {
    title: string;
    children: ReactNode;
    aside?: ReactNode;
}) { return <section className="panel"><div className="panel-heading"><h2>{title}</h2>{aside}</div>{children}</section>; }
export function DataTable({ headers, children }: {
    headers: string[];
    children: ReactNode;
}) { return <div className="table-scroll" tabIndex={0} role="region" aria-label={headers.join(', ')}><table><thead><tr>{headers.map(h => <th key={h} scope="col">{h}</th>)}</tr></thead><tbody>{children}</tbody></table></div>; }
export function Pagination({ offset, size, total, busy, onChange }: {
    offset: number;
    size: number;
    total: number;
    busy: boolean;
    onChange: (n: number) => void;
}) { return <nav className="pagination" aria-label="Paginación"><button disabled={busy || offset === 0} onClick={() => onChange(Math.max(0, offset - size))}>Anterior</button><span>{offset + 1}–{Math.min(offset + size, total)} de {total} · orden cronológico</span><button disabled={busy || offset + size >= total || offset + size > 10000} onClick={() => onChange(offset + size)}>Siguiente</button></nav>; }
export function Facts({ values }: {
    values: [
        string,
        ReactNode
    ][];
}) { return <dl className="facts">{values.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>; }
