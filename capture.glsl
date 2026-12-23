    // Make an SDR copy of HDR surfaces before the 8-bit capture clips them.
    // pixColor is premultiplied, in nits. Keep the display output unchanged.
    if (srcTF == CM_TRANSFER_FUNCTION_ST2084_PQ || srcTF == CM_TRANSFER_FUNCTION_HLG ||
        srcTF == CM_TRANSFER_FUNCTION_EXT_LINEAR) {
        vec3 rgb = max(pixColor.rgb, vec3(0.0)) / (203.0 * max(pixColor.a, 0.001));
        // Preserve midtones, then roll off the brightest channel with unit
        // slope at the knee. Apply the same gain to all three channels.
        float peak = max(rgb.r, max(rgb.g, rgb.b));
        const float knee = 0.55;
        if (peak > knee) {
            float excess = peak - knee;
            float mapped = knee + excess / (1.0 + excess / (1.0 - knee));
            rgb *= mapped / peak;
        }
        mirrorColor = vec4(tfSRGB(rgb) * pixColor.a, pixColor.a);
    }
