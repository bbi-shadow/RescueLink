package vn.edu.rescuelink.rescue_link

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import java.security.KeyPairGenerator
import java.security.Signature
import java.security.spec.ECGenParameterSpec
import java.util.UUID

/** JVM crypto/schema tests: do not claim Keystore, SQLite, Nearby or GPS device coverage. */
class ProtocolTest {
    private val key = KeyPairGenerator.getInstance("EC").apply { initialize(ECGenParameterSpec("secp256r1")) }.generateKeyPair()
    private fun body(): JSONObject {
        val now = System.currentTimeMillis()
        return JSONObject().put("protocol_version",1).put("incident_id",UUID.randomUUID().toString())
            .put("origin_key_id",Protocol.hash(key.public.encoded)).put("created_at_ms",now)
            .put("expires_at_ms",now+3_600_000).put("priority",2).put("hop_limit",8)
            .put("text","Diễn tập cần sơ tán").put("location_text","Điểm A").put("people_count",3)
            .put("needs",JSONArray().put("evacuation")).put("is_drill",true)
    }
    private fun packet(body: JSONObject = body()): JSONObject {
        val raw = body.toString().toByteArray(Charsets.UTF_8)
        val signed = Signature.getInstance("SHA256withECDSA").run {
            initSign(key.private); update("RescueLink/v1:".toByteArray()+raw); sign()
        }
        return JSONObject().put("message_id",Protocol.hash(raw)).put("body_b64",Protocol.b64(raw))
            .put("public_key_b64",Protocol.b64(key.public.encoded)).put("signature_b64",Protocol.b64(signed)).put("hop_count",0)
    }
    private fun rejects(packet: JSONObject) {
        assertThrows(Exception::class.java) { Protocol.verify(packet) }
    }
    @Test fun validSignatureSurvivesRelayMetadata() {
        val p = packet().put("hop_count",3)
        assertEquals(2,Protocol.verify(p).getInt("priority"))
        assertEquals(Protocol.hash("abc".toByteArray()),"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    }
    @Test fun signedInvalidSchemaIsRejectedBeforeAcknowledgement() {
        for ((field,value) in listOf("priority" to "2", "people_count" to 1.5, "is_drill" to "true", "accuracy_m" to -1.0, "unexpected" to true, "priority" to 4_294_967_298L)) {
            rejects(packet(body().put(field,value)))
        }
        rejects(packet(body().put("location_captured_at_ms",System.currentTimeMillis()+600_000)))
        rejects(packet().put("hop_count",1.5))
        rejects(packet().put("hop_count",4_294_967_297L))
    }
    @Test fun signatureAndHashTamperingAreRejected() {
        rejects(packet().put("message_id","0".repeat(64)))
        rejects(packet().put("signature_b64",Protocol.b64(byteArrayOf(1,2,3))))
        rejects(packet().put("body_b64",Protocol.b64(body().put("priority",1).toString().toByteArray())))
    }
    @Test fun ttlHopAndCoordinatesEnforced() {
        val now=System.currentTimeMillis()
        val expired=packet(body().put("created_at_ms",now-2000).put("expires_at_ms",now-1000))
        rejects(expired)
        assertNotNull(Protocol.verify(expired,checkExpiry=false))
        rejects(packet().put("hop_count",9))
        rejects(packet(body().put("latitude",91.0).put("longitude",108.0)))
        rejects(packet(body().put("latitude",16.0)))
    }
}
