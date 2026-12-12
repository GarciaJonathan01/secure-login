import axios from 'axios';
import type { FaceData, LoginData, LoginResponse, MessageResponse, RegisterData, SessionStatus } from '@/types';

const api = axios.create({
    headers: { 'Content-Type': 'application/json' },
    timeout: 30000,
});

function clearLegacyRoutingState() {
    sessionStorage.removeItem('pendingAuth');
    sessionStorage.removeItem('authResponse');
}

export const authApi = {
    register: async (data: RegisterData): Promise<MessageResponse> =>
        (await api.post<MessageResponse>('/api/auth/register', data)).data,

    login: async (data: LoginData): Promise<LoginResponse> => {
        clearLegacyRoutingState();
        return (await api.post<LoginResponse>('/api/auth/login', data)).data;
    },

    getSession: async (): Promise<SessionStatus | null> => {
        const response = await api.get<SessionStatus>('/api/auth/session', {
            validateStatus: (status) => status === 200 || status === 403,
        });
        return response.status === 403 ? null : response.data;
    },

    logout: async () => {
        await api.post('/api/auth/logout');
        clearLegacyRoutingState();
        window.location.assign('/login');
    },

    healthCheck: async (): Promise<{ status: string }> =>
        (await api.get('/api/auth/health')).data,
};

export const faceApi = {
    registerFace: async (data: FaceData): Promise<MessageResponse> =>
        (await api.post<MessageResponse>('/api/face/register', data)).data,

    verifyFace: async (data: FaceData): Promise<MessageResponse> =>
        (await api.post<MessageResponse>('/api/face/verify', data)).data,

    getStatus: async (): Promise<{
        user_id: number;
        role: string;
        face_registered: boolean;
        remaining_attempts?: number;
        is_locked?: boolean;
        failed_attempts?: number;
        has_backup_code?: boolean;
    }> => (await api.get('/api/face/status')).data,

    verifyBackupCode: async (code: string): Promise<MessageResponse> =>
        (await api.post<MessageResponse>('/api/face/backup-code/verify', { code })).data,
};

export default api;
