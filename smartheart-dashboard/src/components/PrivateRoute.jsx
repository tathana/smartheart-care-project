import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';

export default function PrivateRoute() {
  const isAuthenticated = !!localStorage.getItem('smartheart_token');
  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace />;
}
