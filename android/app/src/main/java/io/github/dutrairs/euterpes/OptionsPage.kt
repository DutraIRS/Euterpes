package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.OutlinedTextField
import androidx.compose.ui.graphics.Color
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.RadioButton
import androidx.compose.material3.RadioButtonDefaults
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import kotlin.math.roundToInt
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val ThemeNames = mapOf(
    "system" to R.string.theme_system, "light" to R.string.theme_light,
    "dark" to R.string.theme_dark, "sepia" to R.string.theme_sepia,
    "midnight" to R.string.theme_midnight, "contrast" to R.string.theme_contrast,
)

/** The picture delay's step, in milliseconds. */
private const val STEP = 10

/**
 * The Options page, as the desktop's: the theme; the picture's delay behind the sound, set by
 * ear with the metronome ticking; supporting the project (Donate, which a phone
 * keeps here and the tablet's rail also has at its foot); and what the program is.
 */
@Composable
fun OptionsPage(state: AppState) {
    val palette = colours
    val context = LocalContext.current
    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .pagePadding(),
    ) {
        PageTitle(stringResource(R.string.options))
        Column(Modifier.widthIn(max = 560.dp)) {
            Section(stringResource(R.string.theme)) {
                for (name in Themes) {
                    Row(
                        Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(4.dp))
                            .clickable { state.chooseTheme(name) },
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        RadioButton(
                            selected = state.themeName == name,
                            onClick = { state.chooseTheme(name) },
                            colors = RadioButtonDefaults.colors(selectedColor = palette.accent),
                        )
                        Text(stringResource(ThemeNames.getValue(name)), color = palette.text, fontSize = 15.sp)
                    }
                }
            }
            Section(stringResource(R.string.sound)) {
                Text(stringResource(R.string.picture_delay), color = palette.text, fontSize = 15.sp)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    PushButton("−", { state.changePictureDelay(state.pictureDelay - STEP) })
                    Slider(
                        value = state.pictureDelay.toFloat(),
                        onValueChange = { state.changePictureDelay((it / STEP).roundToInt() * STEP) },
                        valueRange = 0f..AppState.MAX_PICTURE_DELAY.toFloat(),
                        modifier = Modifier.weight(1f).padding(horizontal = 12.dp),
                        colors = SliderDefaults.colors(
                            thumbColor = palette.accent,
                            activeTrackColor = palette.accent,
                            inactiveTrackColor = palette.borderStrong,
                        ),
                    )
                    PushButton("+", { state.changePictureDelay(state.pictureDelay + STEP) })
                }
                Text(
                    stringResource(R.string.picture_delay_ms, state.pictureDelay),
                    color = palette.text,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.SemiBold,
                )
                Spacer(Modifier.height(6.dp))
                Text(stringResource(R.string.picture_delay_hint), color = palette.textSecondary, fontSize = 14.sp)
                Spacer(Modifier.height(10.dp))
                PushButton(
                    stringResource(if (state.metronomeOn) R.string.stop_trying else R.string.try_metronome),
                    { state.setMetronome(!state.metronomeOn) },
                    checked = state.metronomeOn,
                )
            }
            Section(stringResource(R.string.page_practice)) { PracticeOptionsSection(state.practice.look) }
            Section(stringResource(R.string.donate)) {
                Text(stringResource(R.string.donate_why), color = palette.textSecondary, fontSize = 14.sp)
                Spacer(Modifier.height(10.dp))
                ToolButton(
                    "heart",
                    stringResource(R.string.donate),
                    { donate(context, state) },
                    label = stringResource(R.string.donate_kofi),
                    tint = palette.heart,
                )
            }
            Section(stringResource(R.string.about_title)) {
                Text(
                    stringResource(R.string.about, stringResource(R.string.app_name), state.version),
                    color = palette.textSecondary,
                    fontSize = 14.sp,
                )
            }
        }
    }
}

/** The effects of a note you hit, their colours, and the cursor, as the desktop's options. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun PracticeOptionsSection(look: PracticeLook) {
    val palette = colours

    @Composable
    fun Heading(text: Int) {
        Spacer(Modifier.height(10.dp))
        Text(stringResource(text), color = palette.textSecondary, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
    }

    Heading(R.string.note_you_hit)
    val effects = look.effects
    for ((effect, name) in Effects) {
        CheckRow(stringResource(name), effect in effects, { look.toggle(effect, it) })
    }
    Heading(R.string.effect_colours)
    Text(stringResource(R.string.effect_colours_hint), color = palette.textSecondary, fontSize = 13.sp)
    Spacer(Modifier.height(6.dp))
    Choice(
        EffectPalettes.map { stringResource(it.second) },
        EffectPalettes.indexOfFirst { it.first == look.palette }.coerceAtLeast(0),
        { look.palette = EffectPalettes[it].first },
    )
    if (look.palette == "custom") {
        for ((chosen, choose) in listOf<Pair<Int, (Int) -> Unit>>(
            look.first to { look.first = it },
            look.second to { look.second = it },
            look.third to { look.third = it },
        )) {
            FlowRow(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                for (swatch in Swatches) {
                    Box(
                        Modifier
                            .size(30.dp)
                            .clip(CircleShape)
                            .background(Color(swatch))
                            .border(if (swatch == chosen) 3.dp else 1.dp, if (swatch == chosen) palette.text else palette.border, CircleShape)
                            .clickable { choose(swatch) },
                    )
                }
            }
        }
    }
    Heading(R.string.the_cursor)
    Choice(
        CursorStyles.map { stringResource(it.second) },
        CursorStyles.indexOfFirst { it.first == look.cursorStyle }.coerceAtLeast(0),
        { look.cursorStyle = CursorStyles[it].first },
    )
    val emoji = look.cursorStyle.endsWith("emoji")
    if (emoji) {
        FlowRow(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            for (offered in CursorEmoji) {
                PushButton(offered, { look.cursorEmoji = offered }, checked = look.cursorEmoji == offered)
            }
        }
        OutlinedTextField(
            value = look.cursorEmoji,
            onValueChange = { look.cursorEmoji = it },
            label = { Text(stringResource(R.string.cursor_emoji_own)) },
            singleLine = true,
            modifier = Modifier.padding(top = 8.dp).width(200.dp),
        )
    }
    if (look.cursorStyle != "bar") {
        Row(
            Modifier.padding(top = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(stringResource(R.string.cursor_size), color = palette.text, fontSize = 14.sp)
            Stepper(
                "${look.cursorSize} %",
                { look.cursorSize = (look.cursorSize - 10).coerceAtLeast(40) },
                { look.cursorSize = (look.cursorSize + 10).coerceAtMost(300) },
                stringResource(R.string.less),
                stringResource(R.string.more_of),
            )
        }
    }
}

/** A titled card of the Options page. */
@Composable
private fun Section(title: String, content: @Composable () -> Unit) {
    val palette = colours
    Spacer(Modifier.height(16.dp))
    Column(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(6.dp))
            .background(palette.surface)
            .border(1.dp, palette.border, RoundedCornerShape(6.dp))
            .padding(16.dp),
    ) {
        Text(title, color = palette.text, fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(8.dp))
        content()
    }
}
