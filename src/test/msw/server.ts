import { setupServer } from 'msw/node';
import { remediationHandlers } from './handlers';

export const server = setupServer(...remediationHandlers);
