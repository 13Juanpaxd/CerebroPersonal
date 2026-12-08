/* Adapted from RonyxDumb/mkds, commit 4837cbcc00cb30b9efc6c3ba003478f00b2124e9.
 * libs/NitroSystem/snd/src/capture_output_effect.c: SurroundProc.
 * MIT license: see native_surround.LICENSE. Used through the checked CPU bridge.
 */
#include <stdint.h>

void mkds_surround_native(int16_t *bufferL, int16_t *bufferR, uint32_t len, int32_t history[2]) {
    int16_t saved[2];
    uint32_t sampleCount;
    int32_t savedIndex;
    int32_t tailIndex;
    int32_t delayIndex;
    int32_t newLeft;
    int32_t newRight;
    int32_t diff;
    int16_t *leftPtr;
    int16_t *rightPtr;

    sampleCount = len >> 1;
    for (savedIndex = 0; savedIndex < 2; savedIndex++) {
        diff = *(bufferL + sampleCount + savedIndex - 2) - *(bufferR + sampleCount + savedIndex - 2);
        if (diff < -32768) {
            diff = -32768;
        } else if (diff > 32767) {
            diff = 32767;
        }
        saved[savedIndex] = diff;
    }
    leftPtr = bufferL + (sampleCount - 1);
    rightPtr = bufferR + (sampleCount - 1);
    for (; leftPtr >= bufferL + 2; leftPtr--, rightPtr--) {
        diff = leftPtr[-2] - rightPtr[-2];
        newLeft = leftPtr[0] + diff;
        newRight = rightPtr[0] - diff;
        if (diff >= 0) {
            if (newLeft < 32767) {
                leftPtr[0] = newLeft;
            } else {
                leftPtr[0] = 32767;
            }
            if (newRight > -32768) {
                rightPtr[0] = newRight;
            } else {
                rightPtr[0] = -32768;
            }
        } else {
            if (newLeft > -32768) {
                leftPtr[0] = newLeft;
            } else {
                leftPtr[0] = -32768;
            }
            if (newRight < 32767) {
                rightPtr[0] = newRight;
            } else {
                rightPtr[0] = 32767;
            }
        }
    }
    for (tailIndex = 1; tailIndex >= 0; tailIndex--) {
        newLeft = bufferL[tailIndex] + history[tailIndex];
        if (newLeft < -32768) {
            newLeft = -32768;
        } else if (newLeft > 32767) {
            newLeft = 32767;
        }
        bufferL[tailIndex] = newLeft;
        newRight = bufferR[tailIndex] - history[tailIndex];
        if (newRight < -32768) {
            newRight = -32768;
        } else if (newRight > 32767) {
            newRight = 32767;
        }
        bufferR[tailIndex] = newRight;
    }
    for (delayIndex = 0; delayIndex < 2; delayIndex++) {
        history[delayIndex] = saved[delayIndex];
    }
}

