package vn.edu.rescuelink.rescue_link

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.util.Base64
import java.security.AlgorithmParameters
import org.json.JSONObject
import java.security.KeyFactory
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.MessageDigest
import java.security.Signature
import java.security.interfaces.ECPublicKey
import java.security.spec.ECGenParameterSpec
import java.security.spec.X509EncodedKeySpec
import java.util.UUID

object Protocol {
    const val MAX_TTL = 86_400_000L
    const val MAX_PACKET = 30_000
    private const val ALIAS = "rescuelink-drill-p256-v1"
    private val domain = "RescueLink/v1:".toByteArray(Charsets.UTF_8)
    fun b64(bytes: ByteArray): String = Base64.getEncoder().encodeToString(bytes)
    fun unb64(text: String): ByteArray {
        val bytes = Base64.getDecoder().decode(text)
        require(b64(bytes) == text) { "Base64 không chuẩn" }
        return bytes
    }
    fun hash(bytes: ByteArray): String = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
    @Synchronized private fun keys(): KeyStore {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        if (!store.containsAlias(ALIAS)) {
            val generator = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, "AndroidKeyStore")
            generator.initialize(KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_SIGN or KeyProperties.PURPOSE_VERIFY)
                .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
                .setDigests(KeyProperties.DIGEST_SHA256).build())
            generator.generateKeyPair()
        }
        return store
    }
    fun nodeId(): String = hash(keys().getCertificate(ALIAS).publicKey.encoded)
    fun create(input: JSONObject): JSONObject {
        val now = System.currentTimeMillis()
        val keyStore = keys()
        val publicDer = keyStore.getCertificate(ALIAS).publicKey.encoded
        val body = JSONObject()
            .put("protocol_version", 1).put("incident_id", UUID.randomUUID().toString())
            .put("origin_key_id", hash(publicDer)).put("created_at_ms", now)
            .put("expires_at_ms", now + MAX_TTL).put("priority", input.getInt("priority"))
            .put("hop_limit", 8).put("text", input.getString("text").trim())
            .put("location_text", input.getString("location_text").trim())
            .put("people_count", input.getInt("people_count"))
            .put("needs", input.getJSONArray("needs")).put("is_drill", true)
        if (input.has("sender_account_id") && !input.isNull("sender_account_id")) body.put("sender_account_id", input.getString("sender_account_id"))
        for (field in listOf("latitude", "longitude", "accuracy_m", "location_captured_at_ms")) {
            if (input.has(field) && !input.isNull(field)) body.put(field, input.get(field))
        }
        validateBody(body, now, true)
        val raw = body.toString().toByteArray(Charsets.UTF_8)
        val signature = Signature.getInstance("SHA256withECDSA").run {
            initSign(keyStore.getKey(ALIAS, null) as java.security.PrivateKey)
            update(domain + raw)
            sign()
        }
        return JSONObject().put("message_id", hash(raw)).put("body_b64", b64(raw))
            .put("public_key_b64", b64(publicDer)).put("signature_b64", b64(signature)).put("hop_count", 0)
    }
    fun body(envelope: JSONObject): JSONObject = JSONObject(String(unb64(envelope.getString("body_b64")), Charsets.UTF_8))
    fun verify(envelope: JSONObject, checkExpiry: Boolean = true): JSONObject {
        require(envelope.toString().toByteArray(Charsets.UTF_8).size <= MAX_PACKET) { "Gói quá lớn" }
        require(envelope.keys().asSequence().toSet() == setOf("message_id", "body_b64", "public_key_b64", "signature_b64", "hop_count")) { "Envelope có trường sai" }
        require(envelope.get("hop_count") is Int || envelope.get("hop_count") is Long) { "Hop phải là số nguyên" }
        val raw = unb64(envelope.getString("body_b64"))
        require(raw.size <= 10000 && hash(raw) == envelope.getString("message_id")) { "Sai hash" }
        val publicDer = unb64(envelope.getString("public_key_b64"))
        val key = KeyFactory.getInstance("EC").generatePublic(X509EncodedKeySpec(publicDer)) as ECPublicKey
        val expected = AlgorithmParameters.getInstance("EC").apply { init(ECGenParameterSpec("secp256r1")) }
            .getParameterSpec(java.security.spec.ECParameterSpec::class.java)
        require(key.params.curve == expected.curve && key.params.generator == expected.generator &&
            key.params.order == expected.order && key.params.cofactor == expected.cofactor) { "Chỉ nhận ECDSA P-256" }
        val valid = Signature.getInstance("SHA256withECDSA").run {
            initVerify(key); update(domain + raw); verify(unb64(envelope.getString("signature_b64")))
        }
        require(valid) { "Chữ ký không hợp lệ" }
        val body = JSONObject(String(raw, Charsets.UTF_8))
        require(hash(publicDer) == body.getString("origin_key_id")) { "Sai khóa nguồn" }
        validateBody(body, System.currentTimeMillis(), checkExpiry)
        require(envelope.getLong("hop_count") in 0L..body.getLong("hop_limit")) { "Vượt số chặng" }
        return body
    }
    private fun validateBody(body: JSONObject, now: Long, checkExpiry: Boolean) {
        val required = setOf("protocol_version", "incident_id", "origin_key_id", "created_at_ms", "expires_at_ms", "priority", "hop_limit", "text", "location_text", "people_count", "needs", "is_drill")
        val optional = setOf("latitude", "longitude", "accuracy_m", "location_captured_at_ms", "sender_account_id")
        val fields = body.keys().asSequence().toSet()
        require(fields.containsAll(required) && (fields - required - optional).isEmpty()) { "Schema SOS không hợp lệ" }
        for (field in listOf("protocol_version", "created_at_ms", "expires_at_ms", "priority", "hop_limit", "people_count")) {
            require(body.get(field) is Int || body.get(field) is Long) { "$field phải là số nguyên" }
        }
        for (field in listOf("incident_id", "origin_key_id", "text", "location_text")) require(body.get(field) is String)
        require(body.getString("origin_key_id").matches(Regex("[a-f0-9]{64}")))
        require(body.getLong("protocol_version") == 1L && body.get("is_drill") == true) { "Chỉ nhận dữ liệu diễn tập" }
        UUID.fromString(body.getString("incident_id"))
        if (body.has("sender_account_id") && !body.isNull("sender_account_id")) UUID.fromString(body.getString("sender_account_id"))
        require(body.getLong("priority") in 1L..3L && body.getLong("hop_limit") in 1L..8L)
        require(body.getLong("people_count") in 1L..1000L)
        require(body.getString("text").trim().length in 3..1000)
        require(body.getString("location_text").trim().length in 1..250)
        val needs = body.getJSONArray("needs")
        require(needs.length() <= 5)
        for (i in 0 until needs.length()) require(needs.getString(i) in listOf("medical", "evacuation", "food", "water", "other"))
        val start = body.getLong("created_at_ms")
        val end = body.getLong("expires_at_ms")
        require(Math.subtractExact(end, start) in 1..MAX_TTL) { "TTL không hợp lệ" }
        require(start <= now + 300_000) { "Đồng hồ máy gửi sai quá 5 phút" }
        if (checkExpiry) require(end > now) { "Tin đã hết hạn" }
        val hasLat = body.has("latitude") && !body.isNull("latitude")
        val hasLon = body.has("longitude") && !body.isNull("longitude")
        require(hasLat == hasLon)
        for (field in listOf("latitude", "longitude", "accuracy_m")) {
            if (body.has(field) && !body.isNull(field)) require(body.get(field) is Number && body.getDouble(field).isFinite())
        }
        if (body.has("accuracy_m") && !body.isNull("accuracy_m")) require(body.getDouble("accuracy_m") >= 0)
        if (body.has("location_captured_at_ms") && !body.isNull("location_captured_at_ms")) {
            require(body.get("location_captured_at_ms") is Int || body.get("location_captured_at_ms") is Long)
            require(body.getLong("location_captured_at_ms") <= start + 300_000) { "Thời điểm GPS không hợp lệ" }
        }
        if (hasLat) {
            require(body.getDouble("latitude").isFinite() && body.getDouble("latitude") in -90.0..90.0)
            require(body.getDouble("longitude").isFinite() && body.getDouble("longitude") in -180.0..180.0)
        }
    }
}
