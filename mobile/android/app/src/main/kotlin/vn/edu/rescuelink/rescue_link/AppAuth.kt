package vn.edu.rescuelink.rescue_link

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Stores the short-lived app session encrypted with a device-local Android Keystore key. */
object AppAuth {
    private const val alias = "rescuelink-app-session-v1"
    private const val prefsName = "rescuelink-app-auth-v1"

    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        if (!store.containsAlias(alias)) {
            val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
            generator.init(KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true).build())
            generator.generateKey()
        }
        return store.getKey(alias, null) as SecretKey
    }

    private fun store(context: Context, value: JSONObject) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key())
        val encrypted = cipher.doFinal(value.toString().toByteArray(Charsets.UTF_8))
        val packed = Base64.encodeToString(cipher.iv, Base64.NO_WRAP) + ":" + Base64.encodeToString(encrypted, Base64.NO_WRAP)
        context.getSharedPreferences(prefsName, Context.MODE_PRIVATE).edit().putString("session", packed).apply()
    }

    private fun read(context: Context): JSONObject? {
        val packed = context.getSharedPreferences(prefsName, Context.MODE_PRIVATE).getString("session", null) ?: return null
        return try {
            val parts = packed.split(":", limit = 2)
            require(parts.size == 2)
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, Base64.decode(parts[0], Base64.NO_WRAP)))
            JSONObject(String(cipher.doFinal(Base64.decode(parts[1], Base64.NO_WRAP)), Charsets.UTF_8))
        } catch (_: Exception) {
            context.getSharedPreferences(prefsName, Context.MODE_PRIVATE).edit().clear().apply()
            null
        }
    }

    fun current(context: Context): JSONObject? {
        val value = read(context) ?: return null
        if (value.optLong("expires_at") <= System.currentTimeMillis() / 1000) {
            logout(context)
            return null
        }
        return JSONObject().put("user_id", value.getString("user_id")).put("username", value.getString("username"))
            .put("expires_at", value.getLong("expires_at"))
    }

    fun logout(context: Context) {
        context.getSharedPreferences(prefsName, Context.MODE_PRIVATE).edit().clear().apply()
    }

    fun register(context: Context, username: String, password: String): JSONObject = authenticate(context, "/api/v1/auth/app/register", username, password)
    fun login(context: Context, username: String, password: String): JSONObject = authenticate(context, "/api/v1/auth/app/login", username, password)

    fun requests(context: Context, offset: Int): JSONObject {
        require(offset >= 0) { "Vị trí trang không hợp lệ" }
        val session = read(context) ?: throw IllegalStateException("Đăng nhập để xem yêu cầu của bạn")
        if (session.optLong("expires_at") <= System.currentTimeMillis() / 1000) {
            logout(context)
            throw IllegalStateException("Phiên đã hết hạn; hãy đăng nhập lại")
        }
        val base = context.getSharedPreferences("gateway", Context.MODE_PRIVATE).getString("base_url", "")!!.trimEnd('/')
        require(base.isNotBlank()) { "Cần lưu URL máy chủ trong tab Tiếp sức" }
        return try {
            request("$base/api/v1/auth/app/requests?limit=50&offset=$offset", JSONObject(), session.getString("access_token"), "GET")
        } catch (e: IllegalStateException) {
            if (e.message?.contains("HTTP 401") == true || e.message?.contains("hết hạn") == true) logout(context)
            throw e
        }
    }

    private fun authenticate(context: Context, path: String, username: String, password: String): JSONObject {
        require(username.isNotBlank() && password.length >= 12) { "Tên đăng nhập cần có và mật khẩu phải từ 12 ký tự" }
        val base = context.getSharedPreferences("gateway", Context.MODE_PRIVATE).getString("base_url", "")!!.trimEnd('/')
        require(base.isNotBlank()) { "Cần lưu URL máy chủ trong tab Tiếp sức trước khi đăng ký/đăng nhập" }
        val response = request("$base$path", JSONObject().put("username", username.trim()).put("password", password), null)
        val token = response.getString("access_token")
        val userId = response.getString("user_id")
        request("$base/api/v1/auth/app/device", JSONObject().put("key_id", Protocol.nodeId()), token)
        store(context, JSONObject().put("access_token", token).put("user_id", userId)
            .put("username", response.getString("username")).put("expires_at", response.getLong("expires_at")))
        return current(context)!!
    }

    private fun request(url: String, body: JSONObject, token: String?, method: String = "POST"): JSONObject {
        var connection: HttpURLConnection? = null
        try {
            connection = URL(url).openConnection() as HttpURLConnection
            connection.instanceFollowRedirects = false
            connection.requestMethod = method
            connection.connectTimeout = 7000
            connection.readTimeout = 7000
            connection.doOutput = method == "POST"
            if (method == "POST") connection.setRequestProperty("Content-Type", "application/json")
            if (token != null) connection.setRequestProperty("Authorization", "Bearer $token")
            if (method == "POST") connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val text = stream?.bufferedReader()?.use { it.readText() } ?: "{}"
            val response = JSONObject(text)
            if (status !in 200..299) throw IllegalStateException(response.optString("detail", "Máy chủ trả HTTP $status"))
            return response
        } catch (e: Exception) {
            if (e is IllegalStateException) throw e
            throw IllegalStateException("Không kết nối được máy chủ: ${e.message ?: e.javaClass.simpleName}", e)
        } finally { connection?.disconnect() }
    }
}
