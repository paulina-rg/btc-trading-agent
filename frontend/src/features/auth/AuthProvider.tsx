import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { AuthContext } from './context';
import { SessionManager } from './session';
export function AuthProvider({ children }: {
    children: ReactNode;
}) {
    const [auth] = useState(() => new SessionManager());
    useEffect(() => {
        void auth.verify();
        let inactive = document.hidden || !document.hasFocus();
        const leave = () => { inactive = true; };
        const enter = () => { if (document.visibilityState === 'visible' && inactive) {
            inactive = false;
            void auth.verify(true);
        } };
        const visibility = () => { if (document.hidden)
            leave();
        else
            enter(); };
        window.addEventListener('blur', leave);
        window.addEventListener('focus', enter);
        document.addEventListener('visibilitychange', visibility);
        return () => { auth.dispose(); window.removeEventListener('blur', leave); window.removeEventListener('focus', enter); document.removeEventListener('visibilitychange', visibility); };
    }, [auth]);
    return <AuthContext value={auth}>{children}</AuthContext>;
}
