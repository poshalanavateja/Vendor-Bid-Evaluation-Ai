import { clsx } from 'clsx';

/** Compose conditional class names used by the shared UI components. */
export function cn(...inputs) {
    return clsx(inputs);
}
