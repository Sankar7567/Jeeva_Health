package com.jeevacare.app

import com.jeevacare.app.data.HealthRecord
import com.jeevacare.app.domain.LocalDocIntelligence
import com.jeevacare.app.security.SecurityUtils
import org.junit.Assert.*
import org.junit.Test

class StandaloneCoreTest {
    @Test
    fun pbkdf2PasswordHashingAndVerification() {
        val h = SecurityUtils.hashPassword("DemoPatient@123")
        assertTrue(SecurityUtils.verifyPassword("DemoPatient@123", h))
        assertFalse(SecurityUtils.verifyPassword("WrongPass", h))
    }

    @Test
    fun localDocIntelligenceExtractsLabsAndDetectsConflicts() {
        val report = """
            Guntur Diagnostic Lab
            Date: 2026-12-05
            HbA1c: 6.6 % (Ref: 4.0 - 5.6 %)
            Fasting Glucose: 114 mg/dL (Ref: 70 - 100 mg/dL)
        """.trimIndent().toByteArray(Charsets.UTF_8)

        val existing = listOf(
            HealthRecord("r1", "p1", null, "lab_test", "Prior Lab", "2026-12-05", null, "Prior", "patient_confirmed", "patient")
        )
        val res = LocalDocIntelligence.process(report, "text/plain", "lab.txt", "p1", "r2", existing)
        assertEquals("lab_report", res.category)
        assertEquals("completed", res.ocrStatus)
        assertTrue(res.labs.size >= 2)
        assertTrue(res.conflicts.isNotEmpty())
    }
}
