package com.jeevacare.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val LightColors = lightColorScheme(
    primary = Color(0xFF145B52),
    onPrimary = Color.White,
    primaryContainer = Color(0xFFDDEFE8),
    onPrimaryContainer = Color(0xFF172B27),
    secondary = Color(0xFF248575),
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFEDF3F0),
    onSecondaryContainer = Color(0xFF172B27),
    tertiary = Color(0xFFC98369),
    background = Color(0xFFF6F8F5),
    onBackground = Color(0xFF172B27),
    surface = Color(0xFFFFFFFF),
    onSurface = Color(0xFF172B27),
    surfaceVariant = Color(0xFFEDF3F0),
    onSurfaceVariant = Color(0xFF647670),
    outline = Color(0xFFE1E9E4),
    error = Color(0xFFBE123C)
)

private val DarkColors = darkColorScheme(
    primary = Color(0xFF79C5B2),
    onPrimary = Color(0xFF0E1918),
    primaryContainer = Color(0xFF1D302D),
    onPrimaryContainer = Color(0xFFECF4F0),
    secondary = Color(0xFF4EA896),
    onSecondary = Color(0xFF0E1918),
    secondaryContainer = Color(0xFF1D302D),
    onSecondaryContainer = Color(0xFFECF4F0),
    tertiary = Color(0xFFC98369),
    background = Color(0xFF0E1918),
    onBackground = Color(0xFFECF4F0),
    surface = Color(0xFF152321),
    onSurface = Color(0xFFECF4F0),
    surfaceVariant = Color(0xFF1D302D),
    onSurfaceVariant = Color(0xFFA8BBB4),
    outline = Color(0xFF29403A),
    error = Color(0xFFFB7185)
)

@Composable
fun JeevaCareTheme(
    darkTheme: Boolean,
    content: @Composable () -> Unit
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        content = content
    )
}
