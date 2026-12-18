import assert from "assert";
import { FastifyInstance } from "fastify";
import fastify from "fastify";
import { fastifyCloudApi } from "../../apps/cloud-api/src/index";

async function runTests() {
  console.log("Running Authentication and Device Pairing Integration Tests...");

  const app: FastifyInstance = fastify();
  await app.register(fastifyCloudApi);
  await app.ready();

  const testEmail = `test_${Date.now()}@example.com`;
  const testPassword = "SecurePassword123!";

  // 1. Test Registration
  const registerResponse = await app.inject({
    method: "POST",
    url: "/api/v1/auth/register",
    payload: { email: testEmail, password: testPassword }
  });

  assert.strictEqual(registerResponse.statusCode, 201);
  const registerData = registerResponse.json();
  assert.strictEqual(registerData.success, true);
  assert.ok(registerData.data.access_token);
  assert.ok(registerData.data.refresh_token);
  assert.ok(registerData.data.user.id);
  const userId = registerData.data.user.id;
  console.log("✓ Registration test passed");

  // 2. Test Login
  const loginResponse = await app.inject({
    method: "POST",
    url: "/api/v1/auth/login",
    payload: { email: testEmail, password: testPassword }
  });

  assert.strictEqual(loginResponse.statusCode, 200);
  const loginData = loginResponse.json();
  assert.strictEqual(loginData.success, true);
  assert.ok(loginData.data.access_token);
  const accessToken = loginData.data.access_token;
  const refreshToken = loginData.data.refresh_token;
  console.log("✓ Login test passed");

  // 3. Test Refresh Token
  const refreshResponse = await app.inject({
    method: "POST",
    url: "/api/v1/auth/refresh",
    payload: { refresh_token: refreshToken }
  });

  assert.strictEqual(refreshResponse.statusCode, 200);
  const refreshData = refreshResponse.json();
  assert.strictEqual(refreshData.success, true);
  assert.ok(refreshData.data.access_token);
  assert.ok(refreshData.data.refresh_token);
  console.log("✓ Refresh token test passed");

  // 4. Test Device Pairing with Authentication
  const pairResponse = await app.inject({
    method: "POST",
    url: "/api/v1/devices/pair",
    headers: { Authorization: `Bearer ${accessToken}` },
    payload: {
      user_id: userId,
      device_name: "Integration Test Workstation",
      public_key: "ed25519_pub_key_test",
      hwid: "hwid_test_123"
    }
  });

  assert.strictEqual(pairResponse.statusCode, 200);
  const pairData = pairResponse.json();
  assert.strictEqual(pairData.success, true);
  assert.ok(pairData.data.device.id);
  const deviceId = pairData.data.device.id;
  console.log("✓ Device pairing test passed");

  // 5. Test Get Devices
  const getDevicesResponse = await app.inject({
    method: "GET",
    url: "/api/v1/devices",
    headers: { Authorization: `Bearer ${accessToken}` }
  });

  assert.strictEqual(getDevicesResponse.statusCode, 200);
  const devicesData = getDevicesResponse.json();
  assert.strictEqual(devicesData.success, true);
  assert.strictEqual(devicesData.data.devices.length, 1);
  console.log("✓ Get devices test passed");

  await app.close();
  console.log("All integration tests passed successfully!");
}

runTests().catch((err) => {
  console.error("Integration test failed:", err);
  process.exit(1);
});
