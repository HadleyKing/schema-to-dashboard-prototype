// src/slices/accountSlice.js

import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import * as accountService from "../services/account.service";

const initialState = {
    user: null,

    access: localStorage.getItem("access"),
    refresh: localStorage.getItem("refresh"),

    isAuthenticated: !!localStorage.getItem("access"),

    loading: false,
    error: null,
};


export const login = createAsyncThunk(
    "account/login",
    async (credentials, thunkAPI) => {
        try {
            const response = await accountService.login(credentials);

            localStorage.setItem("access", response.access);
            localStorage.setItem("refresh", response.refresh);

            return response;
        } catch (err) {
            return thunkAPI.rejectWithValue(err.response?.data || err.message);
        }
    }
);


export const getCurrentUser = createAsyncThunk(
    "account/getCurrentUser",
    async (_, thunkAPI) => {
        try {
            return await accountService.getCurrentUser();
        } catch (err) {
            return thunkAPI.rejectWithValue(err.response?.data || err.message);
        }
    }
);


const accountSlice = createSlice({
    name: "account",

    initialState,

    reducers: {
        logout(state) {
            state.user = null;
            state.access = null;
            state.refresh = null;
            state.isAuthenticated = false;

            localStorage.removeItem("access");
            localStorage.removeItem("refresh");
        },

        clearError(state) {
            state.error = null;
        },
    },

    extraReducers: (builder) => {

        builder

            // Login

            .addCase(login.pending, (state) => {
                state.loading = true;
                state.error = null;
            })

            .addCase(login.fulfilled, (state, action) => {
                state.loading = false;

                state.access = action.payload.access;
                state.refresh = action.payload.refresh;
                state.user = action.payload.user;
                state.isAuthenticated = true;
            })

            .addCase(login.rejected, (state, action) => {
                state.loading = false;
                state.error = action.payload;
            })

            // Current User

            .addCase(getCurrentUser.pending, (state) => {
                state.loading = true;
            })

            .addCase(getCurrentUser.fulfilled, (state, action) => {
                state.loading = false;
                state.user = action.payload;
            })

            .addCase(getCurrentUser.rejected, (state, action) => {
                state.loading = false;
                state.error = action.payload;
            });

    },
});


export const {
    logout,
    clearError,
} = accountSlice.actions;

export default accountSlice.reducer;
