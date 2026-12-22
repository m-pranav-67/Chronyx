import React from 'react';
import { Loader2, Check, AlertCircle } from 'lucide-react';

export type ActionProgressState = 'idle' | 'loading' | 'running' | 'success' | 'error' | 'disabled';

interface ProgressActionButtonProps {
  state: ActionProgressState;
  idleLabel: string;
  loadingLabel?: string;
  runningLabel?: string;
  successLabel?: string;
  errorLabel?: string;
  onClick: () => void;
  variant?: 'primary' | 'secondary';
}

export const ProgressActionButton: React.FC<ProgressActionButtonProps> = ({
  state,
  idleLabel,
  loadingLabel = 'Connecting...',
  runningLabel = 'Running...',
  successLabel = 'Completed',
  errorLabel = 'Unavailable',
  onClick,
  variant = 'primary',
}) => {
  const isBusy = state === 'loading' || state === 'running';
  const isDisabled = state === 'disabled' || isBusy;

  const baseStyles =
    variant === 'primary'
      ? 'bg-[#24D2E9] text-[#121D20] font-semibold hover:bg-[#1EC0D6]'
      : 'border border-[#DCE7E9] bg-white text-[#121D20] hover:bg-[#E9F9FB]';

  const stateStyles =
    state === 'success'
      ? 'bg-[#65BFA1]/20 border border-[#65BFA1] text-[#121D20]'
      : state === 'error'
      ? 'bg-[#E58E9C]/20 border border-[#E58E9C] text-[#121D20]'
      : baseStyles;

  const label =
    state === 'loading'
      ? loadingLabel
      : state === 'running'
      ? runningLabel
      : state === 'success'
      ? successLabel
      : state === 'error'
      ? errorLabel
      : idleLabel;

  return (
    <button
      type="button"
      disabled={isDisabled}
      onClick={onClick}
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-[#24D2E9]/50 disabled:cursor-not-allowed disabled:opacity-60 ${stateStyles}`}
    >
      {isBusy && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
      {state === 'success' && <Check className="h-3.5 w-3.5 text-[#65BFA1]" />}
      {state === 'error' && <AlertCircle className="h-3.5 w-3.5 text-[#E58E9C]" />}
      <span>{label}</span>
    </button>
  );
};
