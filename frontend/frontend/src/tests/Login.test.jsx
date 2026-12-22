import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import Login from '../pages/Login';
import { AuthContext } from '../context/AuthContext';

function renderLogin(loginMock) {
  return render(
    <MemoryRouter>
      <AuthContext.Provider
        value={{
          user: null,
          isAuthenticated: false,
          loading: false,
          login: loginMock,
          logout: vi.fn(),
          updateUser: vi.fn(),
        }}
      >
        <Login />
      </AuthContext.Provider>
    </MemoryRouter>
  );
}

describe('Login page', () => {
  it('shows invalid credentials error when login fails', async () => {
    const loginMock = vi.fn().mockRejectedValue({
      error: 'invalid_credentials',
      message: 'Invalid credentials.',
    });
    renderLogin(loginMock);

    fireEvent.change(screen.getByLabelText(/Email/i), { target: { value: 'user@example.com' } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: 'WrongPass@1' } });
    fireEvent.click(screen.getByRole('button', { name: /^Login$/i }));

    await waitFor(() => {
      expect(screen.getByText(/Invalid credentials\. Please check your password\./i)).toBeInTheDocument();
    });
    expect(loginMock).toHaveBeenCalledWith({ email: 'user@example.com', password: 'WrongPass@1' });
  });

  it('shows resend verification button when email is not verified', async () => {
    const loginMock = vi.fn().mockRejectedValue({
      error: 'email_not_verified',
      message: 'Please verify email.',
    });
    renderLogin(loginMock);

    fireEvent.change(screen.getByLabelText(/Email/i), { target: { value: 'new@example.com' } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: 'ValidPass@1' } });
    fireEvent.click(screen.getByRole('button', { name: /^Login$/i }));

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Resend Verification Email/i })).toBeInTheDocument();
    });
  });
});
