import api, { authApi, faceApi } from '@/services/api';

jest.mock('axios', () => ({
  create: () => ({ get: jest.fn(), post: jest.fn() }),
}));

beforeEach(() => {
  jest.resetAllMocks();
  sessionStorage.clear();
});

test('login uses the same-origin API and clears legacy browser storage', async () => {
  sessionStorage.setItem('pendingAuth', 'legacy-state');
  sessionStorage.setItem('authResponse', 'legacy-state');
  const publicMetadata = {
    user: { id: 1, username: 'synthetic', face_registered: false },
    requires_face_registration: true,
  };
  jest.mocked(api.post).mockResolvedValue({ data: publicMetadata });
  const result = await authApi.login({ username: 'synthetic', password: 'fictional fixture' });
  expect(api.post).toHaveBeenCalledWith('/api/auth/login', {
    username: 'synthetic', password: 'fictional fixture',
  });
  expect(result).toEqual(publicMetadata);
  expect(sessionStorage.getItem('pendingAuth')).toBeNull();
  expect(sessionStorage.getItem('authResponse')).toBeNull();
});

test('unauthenticated cookie lookup returns no session', async () => {
  jest.mocked(api.get).mockResolvedValue({ status: 403 });
  await expect(authApi.getSession()).resolves.toBeNull();
  expect(api.get).toHaveBeenCalledWith('/api/auth/session', expect.anything());
});

test('facial verification lets the browser handle cookie rotation', async () => {
  jest.mocked(api.post).mockResolvedValue({ data: { success: true, message: 'Synthetic response' } });
  await expect(faceApi.verifyFace({ image_data: 'synthetic' })).resolves.toMatchObject({ success: true });
  expect(api.post).toHaveBeenCalledWith('/api/face/verify', { image_data: 'synthetic' });
});
