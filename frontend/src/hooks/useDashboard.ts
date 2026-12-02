import type { ControlCoordinator } from '../features/system/controlCoordinator';
import { useCallback, useEffect, useRef, useState } from 'react';
import { dashboard } from '../api/contracts';
import type { Dashboard } from '../api/contracts';
import { useAuth } from '../features/auth/context';
import { PassivePoll } from './polling';
export function useDashboard(controls: ControlCoordinator) {
    const auth = useAuth();
    const [data, setData] = useState<Dashboard | null>(null);
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(true);
    const poll = useRef<PassivePoll | null>(null);
    const preparing = useRef(false);
    useEffect(() => {
        let alive = true;
        const worker = new PassivePoll(async (signal) => {
            const ticket = controls.beginObservation('poll');
            try {
                const value = await auth.request('dashboard', dashboard, { signal });
                if (alive && !signal.aborted) {
                    controls.observe({ status:value.state.status, generation:value.generation, preparing:value.dependency_status?.preparing }, ticket);
                    preparing.current = value.dependency_status?.preparing === true;
                    setData(old => old && old.generation > value.generation ? old : value);
                    setError('');
                }
            }
            catch {
                if (alive && !signal.aborted) {
                    controls.readingFailed(ticket);
                    setError('Backend no disponible o consulta rechazada. Los datos anteriores no están actualizados.');
                }
            }
            finally {
                controls.discardObservation(ticket);
                if (alive && !signal.aborted)
                    setLoading(false);
            }
        }, () => preparing.current ? 2000 : 5000, () => !document.hidden);
        poll.current = worker;
        worker.start();
        const visibility = () => worker.visibility();
        document.addEventListener('visibilitychange', visibility);
        return () => { alive = false; worker.stop(); poll.current = null; document.removeEventListener('visibilitychange', visibility); };
    }, [auth, controls]);
    const refresh = useCallback(() => { void poll.current?.refresh(); }, []);
    return { data, error, loading, refresh };
}
