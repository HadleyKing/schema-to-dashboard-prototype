// src/services/account.service.js

import api from "./api";

export const login = async (credentials) => {
    const { data } = await api.post("/auth/token/", credentials);

    return data;
};

export const getCurrentUser = async () => {
    const { data } = await api.get("/auth/me/");

    return data;
};
