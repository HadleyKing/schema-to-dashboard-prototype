// src/routs.js

import { Route, Routes } from "react-router-dom";
import Login from './pages/Login';
import HomePage from './pages/Home';


const AppRoutes = () => {
  
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/login" element={<Login />} />
    </Routes>
  );
};

export default AppRoutes;
