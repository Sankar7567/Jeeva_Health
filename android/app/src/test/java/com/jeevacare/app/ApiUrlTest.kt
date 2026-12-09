package com.jeevacare.app

import com.jeevacare.app.network.UrlNormalizer
import org.junit.Assert.assertEquals
import org.junit.Test

class ApiUrlTest {
    @Test
    fun normalizesServerUrls() {
        assertEquals("http://192.168.1.36:8000/api/v1", UrlNormalizer.normalizeBaseUrl("192.168.1.36:8000"))
        assertEquals("http://10.0.2.2:8000/api/v1", UrlNormalizer.normalizeBaseUrl("http://10.0.2.2:8000/"))
        assertEquals("http://localhost:8000/api/v1", UrlNormalizer.normalizeBaseUrl("http://localhost:8000/api/v1"))
    }
}
