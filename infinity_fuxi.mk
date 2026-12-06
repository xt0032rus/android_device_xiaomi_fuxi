#
# Copyright (C) 2024 The LineageOS Project
#
# SPDX-License-Identifier: Apache-2.0
#

# Inherit common AOSP configurations
$(call inherit-product, build/make/target/product/full_base_telephony.mk)
ZYGOTE_FORCE_64 := true
$(call inherit-product, build/make/target/product/core_64_bit.mk)

# Official build & updater configuration
IS_OFFICIAL := true

# The SM8850 composer uses a different display AIDL version.
PRODUCT_SOURCE_ROOT_DIRS += -hardware/qcom-caf/sm8850/display/hal/composer

# Inherit device-specific configurations
$(call inherit-product, device/xiaomi/fuxi/device.mk)

# Bootanimation
TARGET_SCREEN_WIDTH := 1080

PRODUCT_GMS_CLIENTID_BASE := android-xiaomi

# Inherit ProjectInfinity configurations
$(call inherit-product, vendor/infinity/config/common_full_phone.mk)

PRODUCT_DEVICE := fuxi
PRODUCT_NAME := infinity_fuxi
PRODUCT_BRAND := Xiaomi
PRODUCT_MODEL := 2211133C
PRODUCT_MANUFACTURER := Xiaomi

TARGET_ENABLE_BLUR := true
TARGET_BOOT_ANIMATION_RES := 1080
TARGET_DISABLE_EPPE := true

INFINITY_MAINTAINER := xt0032rus

# Independent OTA feeds for the maintainer's unofficial builds.
ifneq ($(INFINITY_BUILD_TYPE),OFFICIAL)
ifeq ($(WITH_GAPPS),true)
PRODUCT_PACKAGES += UpdaterFuxiGAppsOverlay
else
PRODUCT_PACKAGES += UpdaterFuxiVanillaOverlay
endif
endif
WITH_GAPPS := false

PRODUCT_VENDOR_PROPERTIES += ro.soc.manufacturer=Qualcomm

BUILD_FINGERPRINT := Xiaomi/fuxi/fuxi:16/BP2A.250605.031.A3/OS3.0.310.0.WMCCNXM:user/release-keys

PRODUCT_BUILD_PROP_OVERRIDES += \
    BuildDesc="fuxi-user 16 BP2A.250605.031.A3 OS3.0.310.0.WMCCNXM release-keys" \
    BuildFingerprint=$(BUILD_FINGERPRINT) \
    DeviceName=fuxi \
    DeviceProduct=fuxi
