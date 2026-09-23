// src/pages/Login

import { useEffect } from "react";
import { Alert, Button, Card, Form, Input, Layout, message, Typography } from "antd";
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { login } from '../slices/accountSlice';


const Login = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { isAuthenticated, loading, error } = useSelector((state) => state.account);

  const onFinish = async (values) => {
    dispatch(login(values))
      .unwrap()
      .then(() => {
        message.success("Login successful");
      })
      .catch((err) => {
        message.error(err?.detail || "Login failed. Please check your credentials.");
      });
  };

  useEffect(() => {
    if (isAuthenticated) {
      navigate('/');
    }
  }, [isAuthenticated, navigate]);

  return (
    <Layout className="page-shell centered-page">
      <Card className="login-card">
          <Typography.Title level={1}>Sign in</Typography.Title>
          <Typography.Paragraph type="secondary">
            Use a Django account to access the application.
          </Typography.Paragraph>
          <Form name="login_form" layout="vertical" onFinish={onFinish}>
            <Form.Item
              name="username"
              label="Username"
              rules={[{ required: true, message: 'Please input your username!' }]}
            >
              <Input
                autoComplete="username"
              />
            </Form.Item>

            <Form.Item
              name="password"
              label="Password"
              rules={[{ required: true, message: 'Please input your Password!' }]}
            >
              <Input.Password
                autoComplete="current-password"
              />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" block loading={loading}>
                Log in
              </Button>
            </Form.Item>
          </Form>
          {error && <Alert type="error" message={error.detail || "Unable to sign in"} />}
      </Card>
    </Layout>
  );
};

export default Login;
