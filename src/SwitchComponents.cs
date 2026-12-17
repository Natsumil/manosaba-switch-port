using System;
using Il2CppInterop.Runtime.Attributes;
using UnityEngine;

namespace ManosabaSwitchPort;

/// <summary>
/// Re-implementation of the TitleScreenEffect aspect-ratio scaling behaviour.
/// Scales the title effect root transform proportionally when aspect ratio is narrower than 16:9.
/// </summary>
public class SwitchTitleScreenEffect : MonoBehaviour
{
    public Transform RootTransform;
    private Vector3 _defaultRootScale;
    private bool _initialized;
    private int _lastWidth;
    private int _lastHeight;

    public SwitchTitleScreenEffect(IntPtr ptr) : base(ptr) { }

    private void Awake()
    {
        EnsureInit();
        ApplyAspectScale();
    }

    private void OnEnable()
    {
        EnsureInit();
        ApplyAspectScale();
    }

    private void Update()
    {
        if (Screen.width != _lastWidth || Screen.height != _lastHeight)
        {
            EnsureInit();
            ApplyAspectScale();
        }
    }

    [HideFromIl2Cpp]
    private void EnsureInit()
    {
        if (_initialized) return;
        if (RootTransform == null)
        {
            RootTransform = transform.childCount > 0 ? transform.GetChild(0) : transform;
        }
        _defaultRootScale = RootTransform != null ? RootTransform.localScale : Vector3.one;
        _initialized = true;
    }

    [HideFromIl2Cpp]
    public void ApplyAspectScale()
    {
        if (RootTransform == null || Screen.height <= 0) return;
        _lastWidth = Screen.width;
        _lastHeight = Screen.height;
        // Exact Switch formula: fminf(((float)Screen.width / Screen.height) * 0.0625f * 9.0f, 1.0f)
        float scale = Mathf.Min(((float)Screen.width / Screen.height) * (9f / 16f), 1f);
        RootTransform.localScale = new Vector3(
            scale * _defaultRootScale.x,
            scale * _defaultRootScale.y,
            _defaultRootScale.z != 0f ? _defaultRootScale.z : 1f
        );
    }
}

/// <summary>
/// Re-implementation of SpriteLocalCoords UV remapping for ObjectionCutIn_w sprites.
/// Computes normalized SpriteAtlas sub-rect and assigns it to _UVRemap via MaterialPropertyBlock.
/// </summary>
public class SwitchSpriteLocalCoords : MonoBehaviour
{
    private static readonly int s_uvRemap = Shader.PropertyToID("_UVRemap");
    public SpriteRenderer SpriteRenderer;
    public bool UsePropertyBlock = true;
    private MaterialPropertyBlock _mpb;

    public SwitchSpriteLocalCoords(IntPtr ptr) : base(ptr) { }

    private void OnEnable()
    {
        ApplyUvRemap();
    }

    [HideFromIl2Cpp]
    public void ApplyUvRemap()
    {
        if (SpriteRenderer == null) SpriteRenderer = GetComponent<SpriteRenderer>();
        if (SpriteRenderer == null) return;
        var sprite = SpriteRenderer.sprite;
        if (sprite == null) return;
        var tex = sprite.texture;
        if (tex == null) return;

        Rect rect = sprite.textureRect;
        Vector2 texel = tex.texelSize;
        Vector4 uvRemap = new Vector4(
            rect.x * texel.x,
            rect.y * texel.y,
            rect.width * texel.x,
            rect.height * texel.y
        );

        if (!UsePropertyBlock && Application.isPlaying)
        {
            var mat = SpriteRenderer.material;
            if (mat != null) mat.SetVector(s_uvRemap, uvRemap);
        }
        else
        {
            _mpb ??= new MaterialPropertyBlock();
            SpriteRenderer.GetPropertyBlock(_mpb);
            _mpb.SetVector(s_uvRemap, uvRemap);
            SpriteRenderer.SetPropertyBlock(_mpb);
        }
    }

    private void OnDisable()
    {
        if (!UsePropertyBlock && Application.isPlaying && SpriteRenderer != null)
        {
            var mat = SpriteRenderer.material;
            if (mat != null) Destroy(mat);
        }
    }
}
