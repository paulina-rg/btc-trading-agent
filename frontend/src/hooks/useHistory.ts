import { useEffect, useState } from 'react';
import type { Decoder } from '../api/decode';
import { page } from '../api/contracts';
import { useAuth } from '../features/auth/context';
export function useHistory<T>(resource: string, decode: Decoder<T>, revision: number) {
    const auth = useAuth();
    const [refreshCount, setRefreshCount] = useState(0);
    const [offset, setOffset] = useState(0);
    const [rows, setRows] = useState<T[]>([]);
    const [busy, setBusy] = useState(true);
    const [error, setError] = useState('');
    useEffect(() => {
        const controller = new AbortController();
        let alive = true;
        queueMicrotask(() => { if (alive) {
            setBusy(true);
            setRows([]);
            setError('');
        } });
        auth.request(`dashboard/history/${resource}?limit=20&offset=${offset}`, v => page(v, decode), { signal: controller.signal }).then(value => { if (alive)
            setRows(value.items); }).catch(() => { if (alive && !controller.signal.aborted)
            setError('No se pudo consultar el historial.'); }).finally(() => { if (alive)
            setBusy(false); });
        return () => { alive = false; controller.abort(); };
    }, [auth, resource, decode, offset, revision, refreshCount]);
    return { rows, offset, setOffset, busy, error, refresh: () => setRefreshCount(n => n + 1) };
}
