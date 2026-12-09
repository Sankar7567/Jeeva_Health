package com.jeevacare.app.security

import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

object SecurityUtils {
    private val rng = SecureRandom()

    fun hashPassword(password: String): String {
        val salt = ByteArray(16).also { rng.nextBytes(it) }
        val derived = pbkdf2(password, salt)
        return "pbkdf2$${salt.toHex()}$${derived.toHex()}"
    }

    fun verifyPassword(password: String, stored: String): Boolean {
        return try {
            val parts = stored.split("$")
            if (parts.size != 3 || parts[0] != "pbkdf2") return false
            val salt = parts[1].fromHex()
            val expected = parts[2].fromHex()
            val actual = pbkdf2(password, salt)
            MessageDigest.isEqual(actual, expected)
        } catch (_: Exception) {
            false
        }
    }

    private fun pbkdf2(password: String, salt: ByteArray): ByteArray {
        val spec = PBEKeySpec(password.toCharArray(), salt, 65536, 256)
        return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).encoded
    }

    fun sha256Bytes(bytes: ByteArray): String {
        return MessageDigest.getInstance("SHA-256").digest(bytes).toHex()
    }

    fun sha256Text(text: String): String = sha256Bytes(text.toByteArray(Charsets.UTF_8))

    fun generateRecoveryCode(): String {
        val b = ByteArray(4).also { rng.nextBytes(it) }
        return "JC-${b.toHex().uppercase()}"
    }

    fun generateToken(): String {
        val b = ByteArray(32).also { rng.nextBytes(it) }
        return b.toHex()
    }

    private fun ByteArray.toHex(): String = joinToString("") { "%02x".format(it) }

    private fun String.fromHex(): ByteArray {
        check(length % 2 == 0)
        return chunked(2).map { it.toInt(16).toByte() }.toByteArray()
    }
}
