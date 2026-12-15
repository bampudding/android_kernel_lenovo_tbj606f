package dev.heart.p11desktopcrop;
final class CropPolicy {
    static boolean eligible(int type, int flags, int roots, int count, int mode,
            boolean independent, boolean freeform, int activityType, int userId,
            int startDisplay, int endDisplay, int startRotation, int endRotation,
            boolean sameBounds, int width, int height) {
        return type == 1 && flags == 0 && roots == 1 && count >= 1 && mode == 1
                && independent && freeform && activityType == 1 && userId == 0
                && startDisplay == 0 && endDisplay == 0 && startRotation == endRotation
                && sameBounds && width > 0 && height > 0;
    }
}
