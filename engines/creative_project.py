"""Materialize a reviewed creative brief in a fresh generated Android project."""
from pathlib import Path
import re
from . import brand, color_registry, creative_palette, design
from .common import require, number, json_text, write_new

ANDROID = 'http://schemas.android.com/apk/res/android'
LAYOUT_BOUNDS = {'padding_dp':(8,48), 'gap_dp':(4,40), 'max_width_dp':(280,960),
                 'heading_sp':(20,64), 'action_sp':(12,24), 'corner_dp':(0,32)}
COMMANDS = {'M':2, 'L':2, 'Q':4, 'C':6, 'Z':0}


def _paint(value):
    design.rgb(value)
    return value.upper()


def _path(commands):
    require(isinstance(commands,list) and 3<=len(commands)<=128,'Invalid path command count')
    lines=[]
    opened=False
    segments=0
    closed=0
    for command in commands:
        require(isinstance(command,list) and command and isinstance(command[0],str)
                and command[0] in COMMANDS,'Unsupported vector command')
        op=command[0]
        require(len(command)==1+COMMANDS[op],'Invalid vector command arity')
        values=[number(x,21,87) for x in command[1:]]
        # A convex 66-unit diameter circle bounds all Bezier control points.
        require(all((x-54)**2+(y-54)**2<=33**2 for x,y in zip(values[::2],values[1::2])),
                'Foreground control point outside conservative adaptive icon safe zone')
        if op=='M':
            require(not opened,'Close each subpath before starting another')
            opened=True
            segments=0
        elif op=='Z':
            require(opened and segments>=2,'Close a nontrivial subpath')
            opened=False
            closed+=1
        else:
            require(opened,'Path must start with M')
            segments+=1
        lines.append(op+(' '+ ' '.join(format(x,'.6f').rstrip('0').rstrip('.') for x in values) if values else ''))
    require(not opened and closed,'Closed subpaths required')
    return ' '.join(lines)


def _paths(rows, monochrome=False):
    require(isinstance(rows,list) and 1<=len(rows)<=24,'Invalid vector path inventory')
    result=[]
    for row in rows:
        brand.fields(row,('commands',) if monochrome else ('fill','commands'))
        require(set(row)==({'commands'} if monochrome else {'fill','commands'}),'Incomplete vector path')
        result.append(('#FFFFFF' if monochrome else _paint(row['fill']),_path(row['commands'])))
    return result


def _vector(paths, width=108):
    return (f'<vector xmlns:android="{ANDROID}" android:width="{width}dp" android:height="{width}dp" '
            'android:viewportWidth="108" android:viewportHeight="108">\n'
            + ''.join(f'    <path android:fillColor="{fill}" android:pathData="{data}"/>\n' for fill,data in paths)
            + '</vector>\n')


def _saturation(rgb):
    r,g,b=design.rgb(rgb)
    if max(r,g,b)==min(r,g,b):
        return 0.
    # HSL saturation from integer channels avoids floating-point equality ambiguity.
    return (max(r,g,b)-min(r,g,b))/(255-abs(max(r,g,b)+min(r,g,b)-255))


def prepare(spec, api):
    brand.fields(spec,('palette','launcher','layout'))
    require(set(spec)=={'palette','launcher','layout'},'Palette, launcher and layout are required')
    report=creative_palette.generate(spec['palette'],color_registry.load(),api)
    require(report['contrast']['status']=='PASS','Creative palette contains failing explicit contrast pairs')
    layout=spec['layout']
    brand.fields(layout,LAYOUT_BOUNDS)
    require(set(layout)==set(LAYOUT_BOUNDS) and all(type(layout[k]) is int and lo<=layout[k]<=hi
            for k,(lo,hi) in LAYOUT_BOUNDS.items()),'Explicit bounded layout dimensions required')
    launcher=spec['launcher']
    brand.fields(launcher,('background','paths','monochrome','principal_paints','rationale','saturation_exception'))
    require({'background','paths','principal_paints','rationale'}<=set(launcher),'Incomplete launcher identity')
    background=_paint(launcher['background'])
    paths=_paths(launcher['paths'])
    mono=_paths(launcher['monochrome'],True) if 'monochrome' in launcher else [
        ('#FFFFFF',data) for _,data in paths]
    rationale=brand.text_field(launcher['rationale'],'launcher rationale',512)
    exception=brand.text_field(launcher['saturation_exception'],'saturation exception',512) if 'saturation_exception' in launcher else None
    raw=launcher['principal_paints']
    require(isinstance(raw,list) and len(raw)<=25,'Invalid principal paint inventory')
    principal=[_paint(p) for p in raw]
    used={background,*(fill for fill,_ in paths)}
    require(len(principal)==len(set(principal)) and set(principal)<=used and all(_saturation(p)>0 for p in principal),
            'Principal paints must be distinct chromatic paints used in the icon')
    require((principal and all(_saturation(p)==1 for p in principal)) or exception,
            'Select 100% HSL principal paints or document a justified exception')
    report['launcher']={'rationale':rationale,'principal_paints':[
        {'hex':p,'hsl_saturation':_saturation(p)} for p in principal],
        'saturation_exception':exception,'safe_zone':'66-unit circle; control points checked',
        'foreground_background_contrast':[{'paint':p,'ratio':round(design.contrast(p,background),4)}
                                           for p in sorted({fill for fill,_ in paths})],
        'visual_review':'not_run'}
    return report,dict(layout),background,paths,mono


def _replace(path, old, new):
    source=path.read_text(encoding='utf-8')
    require(source.count(old)==1,'Creative starter anchor changed: '+path.name)
    path.write_text(source.replace(old,new),encoding='utf-8')


def _write(root, relative, data):
    target=root/relative
    target.parent.mkdir(parents=True,exist_ok=True)
    write_new(target,data)


def _styles(mode, tokens):
    parent='android:style/Theme.Material.Light.NoActionBar' if mode=='light' else 'android:style/Theme.Material.NoActionBar'
    light=design.luminance(tokens['background'])>.179
    items={'android:windowBackground':'@color/ape_background',
           'android:colorBackground':'@color/ape_background',
           'android:textColorPrimary':'@color/ape_on_background',
           'android:colorAccent':'@color/ape_primary',
           'android:statusBarColor':'@color/ape_background',
           'android:windowLightStatusBar':str(light).lower(),
           'android:navigationBarColor':'@color/ape_background'}
    return (f'<resources><style name="AppTheme" parent="{parent}">\n'+
            ''.join(f'    <item name="{key}">{value}</item>\n' for key,value in items.items())+
            '</style></resources>\n')


def _native(activity, layout):
    _replace(activity,'import android.os.Bundle','import android.os.Bundle\nimport android.content.res.ColorStateList\nimport android.graphics.drawable.GradientDrawable\nimport android.graphics.drawable.RippleDrawable\nimport android.view.ViewGroup\nimport android.widget.FrameLayout\nimport android.util.TypedValue')
    _replace(activity,'val margin = (24 * density).toInt()',f'''val margin = ({layout['padding_dp']} * density).toInt()
        val gap = ({layout['gap_dp']} * density).toInt()
        val maxWidth = ({layout['max_width_dp']} * density).toInt()
        fun action(background: Int, foreground: Int) = Button(this).apply {{
            val color = getColor(background)
            val on = getColor(foreground)
            val shape = GradientDrawable().apply {{
                setColor(color)
                cornerRadius = {layout['corner_dp']} * density
            }}
            backgroundTintList = null
            this.background = RippleDrawable(ColorStateList.valueOf((on and 0x00FFFFFF) or 0x33000000), shape, null)
            setTextColor(on)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, {layout['action_sp']}f)
            minHeight = (48 * density).toInt()
            isAllCaps = false
        }}''')
    _replace(activity,'val scroll = ScrollView(this).apply { addView(content) }','''val scroll = ScrollView(this).apply {
            setBackgroundColor(getColor(R.color.ape_background))
            isFillViewport = true
            addView(content, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.CENTER_HORIZONTAL))
            addOnLayoutChangeListener { view, _, _, _, _, _, _, _, _ ->
                val width = (view.width - view.paddingLeft - view.paddingRight).coerceAtLeast(0)
                val target = minOf(width, maxWidth)
                if (target > 0 && content.layoutParams.width != target) {
                    content.layoutParams = content.layoutParams.apply { this.width = target }
                }
            }
        }''')
    _replace(activity,'textSize = 28f',f"textSize = {layout['heading_sp']}f\n            setTextColor(getColor(R.color.ape_on_background))")
    _replace(activity,'content.addView(label)\n        content.addView(Button(this).apply { setText(R.string.increment); setOnClickListener { update(Counter.increment(count)) } })\n        content.addView(Button(this).apply { setText(R.string.reset); setOnClickListener { update(Counter.reset()) } })','''content.addView(label)
        fun addAction(button: Button) {
            content.addView(button, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = gap })
        }
        addAction(action(R.color.ape_primary, R.color.ape_on_primary).apply {
            setText(R.string.increment); setOnClickListener { update(Counter.increment(count)) }
        })
        addAction(action(R.color.ape_surface, R.color.ape_on_surface).apply {
            setText(R.string.reset); setOnClickListener { update(Counter.reset()) }
        })''')


def _compose(activity, layout):
    _replace(activity,'import androidx.compose.foundation.layout.Column','''import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.ui.res.colorResource
import androidx.compose.ui.unit.sp''')
    _replace(activity,'MaterialTheme(colorScheme = if (isSystemInDarkTheme()) darkColorScheme() else lightColorScheme()) {','''val primary = colorResource(R.color.ape_primary)
            val onPrimary = colorResource(R.color.ape_on_primary)
            val background = colorResource(R.color.ape_background)
            val onBackground = colorResource(R.color.ape_on_background)
            val surface = colorResource(R.color.ape_surface)
            val onSurface = colorResource(R.color.ape_on_surface)
            val error = colorResource(R.color.ape_error)
            val onError = colorResource(R.color.ape_on_error)
            val scheme = if (isSystemInDarkTheme()) darkColorScheme(
                primary = primary, onPrimary = onPrimary, background = background,
                onBackground = onBackground, surface = surface, onSurface = onSurface,
                error = error, onError = onError, surfaceTint = primary
            ) else lightColorScheme(
                primary = primary, onPrimary = onPrimary, background = background,
                onBackground = onBackground, surface = surface, onSurface = onSurface,
                error = error, onError = onError, surfaceTint = primary
            )
            MaterialTheme(colorScheme = scheme) {''')
    _replace(activity,'''Surface(modifier = Modifier.fillMaxSize()) {
                    Column(
                        modifier = Modifier.fillMaxSize().safeDrawingPadding().padding(24.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(16.dp, Alignment.CenterVertically)
                    ) {
                        Text(stringResource(R.string.count, count), style = MaterialTheme.typography.headlineMedium)
                        Button(onClick = { update(Counter.increment(count)) }) { Text(stringResource(R.string.increment)) }
                        Button(onClick = { update(Counter.reset()) }) { Text(stringResource(R.string.reset)) }
                    }
                }''',f'''Surface(modifier = Modifier.fillMaxSize(), color = background, contentColor = onBackground) {{
                    Box(modifier = Modifier.fillMaxSize().safeDrawingPadding(), contentAlignment = Alignment.TopCenter) {{
                        Column(
                            modifier = Modifier.widthIn(max = {layout['max_width_dp']}.dp).fillMaxWidth()
                                .verticalScroll(rememberScrollState()).padding({layout['padding_dp']}.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy({layout['gap_dp']}.dp)
                        ) {{
                            Text(stringResource(R.string.count, count), fontSize = {layout['heading_sp']}.sp)
                            Button(onClick = {{ update(Counter.increment(count)) }},
                                modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape({layout['corner_dp']}.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = primary, contentColor = onPrimary)
                            ) {{ Text(stringResource(R.string.increment), fontSize = {layout['action_sp']}.sp) }}
                            Button(onClick = {{ update(Counter.reset()) }},
                                modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape({layout['corner_dp']}.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = surface, contentColor = onSurface)
                            ) {{ Text(stringResource(R.string.reset), fontSize = {layout['action_sp']}.sp) }}
                        }}
                    }}
                }}''')


def materialize(stage, appid, ui, spec):
    """Only called on the private staging directory of a fresh project."""
    stage=Path(stage)
    gradle=(stage/'app/build.gradle.kts').read_text(encoding='utf-8')
    apis=re.findall(r'(?m)^\s*compileSdk\s*=\s*(\d+)\s*$',gradle)
    require(len(apis)==1,'Cannot establish starter compileSdk')
    report,layout,background,paths,mono=prepare(spec,int(apis[0]))
    res=stage/'app/src/main/res'
    for mode,tokens in report['themes'].items():
        folder=res/('values' if mode=='light' else 'values-night')
        _write(folder,'ape_colors.xml','<resources>\n'+''.join(
            f'    <color name="ape_{name}">{value}</color>\n' for name,value in sorted(tokens.items()))+'</resources>\n')
        (folder/'styles.xml').write_text(_styles(mode,tokens),encoding='utf-8')
    # The XML windowLightNavigationBar attribute was added in API 27.
    # Use a conservative readable fallback through API 26; no runtime flags required.
    # An opaque black navigation bar is a platform fallback, not a brand token.
    for mode,tokens in report['themes'].items():
        folder=res/('values-v27' if mode=='light' else 'values-night-v27')
        styles=_styles(mode,tokens)
        light=design.luminance(tokens['background'])>.179
        _write(folder,'styles.xml',styles.replace('</style>',f'<item name="android:windowLightNavigationBar">{str(light).lower()}</item>\n</style>'))
        base=res/('values' if mode=='light' else 'values-night')/'styles.xml'
        _replace(base,'name="android:navigationBarColor">@color/ape_background','name="android:navigationBarColor">#000000')
    _write(res,'drawable/ape_icon_foreground.xml',_vector(paths))
    _write(res,'drawable/ape_icon_monochrome.xml',_vector(mono))
    _write(res,'values/ape_icon_background.xml',f'<resources><color name="ape_icon_background">{background}</color></resources>\n')
    _write(res,'mipmap-anydpi/ic_launcher.xml',_vector([(background,'M0,0 L108,0 L108,108 L0,108 Z'),*paths],48))
    for qualifier in ('mipmap-anydpi-v26','mipmap-anydpi-v33'):
        mono_xml='<monochrome android:drawable="@drawable/ape_icon_monochrome"/>' if qualifier.endswith('33') else ''
        _write(res,qualifier+'/ic_launcher.xml',f'<adaptive-icon xmlns:android="{ANDROID}"><background android:drawable="@color/ape_icon_background"/><foreground android:drawable="@drawable/ape_icon_foreground"/>{mono_xml}</adaptive-icon>\n')
    _replace(stage/'app/src/main/AndroidManifest.xml','android:icon="@drawable/ic_launcher"',
             'android:icon="@mipmap/ic_launcher" android:roundIcon="@mipmap/ic_launcher"')
    (res/'drawable/ic_launcher.xml').unlink()
    activity=stage/'app/src/main/java'/Path(*appid.split('.'))/'MainActivity.kt'
    (_compose if ui=='compose' else _native)(activity,layout)
    _write(stage,'design/creative-brief.json',json_text(spec))
    report.update({'starter_ui':ui,'layout':layout,'applied_color_space':'SRGB',
                   'android_compile_sdk':int(apis[0]),'runtime_validation':'not_run',
                   'note':'Authored creative starter resources and source applied; not a complete product, originality, render, wide-gamut or device certification.'})
    _write(stage,'design/creative-report.json',json_text(report))
