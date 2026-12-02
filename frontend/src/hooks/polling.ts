// Recursive timeout: one in-flight read, no interval, no automatic POST retries.
export class PassivePoll {
    private timer: ReturnType<typeof setTimeout> | undefined;
    private controller: AbortController | undefined;
    private alive = false;
    private again = false;
    private load: (signal: AbortSignal) => Promise<void>;
    private delay: () => number;
    private visible: () => boolean;
    constructor(load: (signal: AbortSignal) => Promise<void>, delay: () => number, visible: () => boolean) { this.load = load; this.delay = delay; this.visible = visible; }
    start() { this.alive = true; void this.refresh(); }
    stop() { this.alive = false; this.again = false; clearTimeout(this.timer); this.controller?.abort(); }
    visibility() { clearTimeout(this.timer); if (!this.visible()) {
        this.again = false;
        this.controller?.abort();
    }
    else
        void this.refresh(); }
    async refresh() {
        clearTimeout(this.timer);
        if (!this.alive || !this.visible())
            return;
        if (this.controller) {
            this.again = true;
            return;
        }
        const controller = new AbortController();
        this.controller = controller;
        try {
            await this.load(controller.signal);
        }
        finally {
            this.controller = undefined;
            if (this.alive && this.visible()) {
                const delay = this.again ? 0 : this.delay();
                this.again = false;
                this.timer = setTimeout(() => void this.refresh(), delay);
            }
        }
    }
}
