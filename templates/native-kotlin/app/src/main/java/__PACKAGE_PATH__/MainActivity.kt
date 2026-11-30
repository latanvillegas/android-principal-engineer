package __APP_ID__

import android.app.Activity
import android.os.Bundle
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val preferences = getSharedPreferences("counter", MODE_PRIVATE)
        var count = preferences.getInt("value", 0).coerceAtLeast(0)
        val density = resources.displayMetrics.density
        val margin = (24 * density).toInt()
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(margin, margin, margin, margin)
        }
        val scroll = ScrollView(this).apply { addView(content) }
        scroll.setOnApplyWindowInsetsListener { view, insets ->
            @Suppress("DEPRECATION")
            view.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop,
                insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
            insets
        }
        val label = TextView(this).apply {
            textSize = 28f
            accessibilityLiveRegion = android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE
        }
        fun render() { label.text = getString(R.string.count, count) }
        fun update(value: Int) { count = value; preferences.edit().putInt("value", value).apply(); render() }
        content.addView(label)
        content.addView(Button(this).apply { setText(R.string.increment); setOnClickListener { update(Counter.increment(count)) } })
        content.addView(Button(this).apply { setText(R.string.reset); setOnClickListener { update(Counter.reset()) } })
        render()
        setContentView(scroll)
        scroll.requestApplyInsets()
    }
}
