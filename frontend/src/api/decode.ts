// Small runtime decoders: all network values start as unknown.
export type Decoder<T> = (value: unknown) => T;
export function object(value: unknown): Record<string, unknown> {
    if (!value || typeof value !== 'object' || Array.isArray(value))
        throw new Error('Respuesta inválida del servidor.');
    return value as Record<string, unknown>;
}
export const text: Decoder<string> = value => { if (typeof value !== 'string' || value.length > 20000)
    throw new Error('Texto inválido.'); return value; };
export const number: Decoder<number> = value => { if (typeof value !== 'number' || !Number.isFinite(value))
    throw new Error('Número inválido.'); return value; };
export const count: Decoder<number> = value => { const n = number(value); if (!Number.isSafeInteger(n) || n < 0)
    throw new Error('Conteo inválido.'); return n; };
export const bool: Decoder<boolean> = value => { if (typeof value !== 'boolean')
    throw new Error('Estado inválido.'); return value; };
export const decimal: Decoder<string> = value => { const s = text(value); if (!/^-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?$/.test(s) || s.length > 160 || !Number.isFinite(Number(s)))
    throw new Error('Decimal inválido.'); return s; };
export const instant: Decoder<string> = value => { const s = text(value); if (!/^\d{4}-\d{2}-\d{2}T.*(?:Z|\+00:00)$/.test(s) || !Number.isFinite(Date.parse(s)))
    throw new Error('Fecha UTC inválida.'); return s; };
export const day: Decoder<string> = value => { const s = text(value); if (!/^\d{4}-\d{2}-\d{2}$/.test(s) || new Date(s + 'T00:00:00Z').toISOString().slice(0, 10) !== s)
    throw new Error('Vela UTC inválida.'); return s; };
export const nullable = <T>(decode: Decoder<T>): Decoder<T | null> => value => value === null ? null : decode(value);
export const array = <T>(decode: Decoder<T>, max = 100): Decoder<T[]> => value => { if (!Array.isArray(value) || value.length > max)
    throw new Error('Lista inválida.'); return value.map(decode); };
export const choice = <T extends string>(...values: T[]): Decoder<T> => value => { if (!values.includes(value as T))
    throw new Error('Código inválido.'); return value as T; };
export function shape<S extends Record<string, Decoder<unknown>>>(schema: S): Decoder<{
    [K in keyof S]: ReturnType<S[K]>;
}> {
    return value => { const raw = object(value); return Object.fromEntries(Object.entries(schema).map(([k, decode]) => [k, decode(raw[k])])) as {
        [K in keyof S]: ReturnType<S[K]>;
    }; };
}
export type Scalar = string | number | boolean | null;
export const scalars: Decoder<Record<string, Scalar>> = value => Object.fromEntries(Object.entries(object(value)).filter(([, v]) => v === null || ['string', 'number', 'boolean'].includes(typeof v)).map(([k, v]) => [k, v as Scalar]));
