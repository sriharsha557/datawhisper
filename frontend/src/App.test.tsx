import React from 'react';
import { render, screen } from '@testing-library/react';
import App from './App';

test('renders main header title', () => {
  render(<App />);
  const titleElement = screen.getByRole('heading', { name: /Analytics Wireframe Studio/i, level: 1 });
  expect(titleElement).toBeInTheDocument();
});

test('renders welcome message', () => {
  render(<App />);
  const welcomeElement = screen.getByRole('heading', { name: /Welcome to Analytics Wireframe Studio/i });
  expect(welcomeElement).toBeInTheDocument();
});

test('renders get started button', () => {
  render(<App />);
  const buttonElement = screen.getByRole('button', { name: /Get Started/i });
  expect(buttonElement).toBeInTheDocument();
});