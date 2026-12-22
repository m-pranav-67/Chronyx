import React, { createContext, useCallback, useContext, useState } from 'react';
import { GlyphIcon } from '../components/icons/GlyphIcon';

export type ToastVariant = 'info' | 'success' | 'warning';

export interface ToastItem {
  id: string;
  title: string;
  description?: string;
  variant: ToastVariant;
}

interface ToastContextValue {
  addToast: (toast: Omit<ToastItem, 'id'>) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const addToast = useCallback(
    (toast: Omit<ToastItem, 'id'>) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev, { ...toast, id }]);
      setTimeout(() => {
        removeToast(id);
      }, 4500);
    },
    [removeToast]
  );

  return (
    <ToastContext.Provider value={{ addToast }}>
      {children}
      <div
        aria-live="polite"
        className="fixed bottom-4 right-4 z-50 flex w-full max-w-sm flex-col gap-2 pointer-events-none px-4 sm:px-0"
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className="pointer-events-auto flex items-start gap-3 rounded-xl border border-[#DCE7E9] bg-white p-3.5 shadow-lg"
          >
            {toast.variant === 'success' && <GlyphIcon name="check" size={16} className="mt-0.5" />}
            {toast.variant === 'info' && <GlyphIcon name="help" size={16} semantic="repository" className="mt-0.5" />}
            {toast.variant === 'warning' && <GlyphIcon name="warning" size={16} className="mt-0.5" />}
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-[#121D20]">{toast.title}</p>
              {toast.description && (
                <p className="mt-0.5 text-xs text-[#64757A] leading-relaxed">{toast.description}</p>
              )}
            </div>
            <button
              type="button"
              onClick={() => removeToast(toast.id)}
              className="rounded p-1 text-[#64757A] hover:bg-[#E9F9FB] hover:text-[#121D20] transition-colors"
              aria-label="Dismiss notification"
            >
              <GlyphIcon name="close" size={14} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = (): ToastContextValue => {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error('useToast must be used within a ToastProvider');
  }
  return ctx;
};
