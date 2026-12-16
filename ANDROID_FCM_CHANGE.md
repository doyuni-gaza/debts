# تعديل Cloudflare Worker لإظهار إشعارات Android الأصلية

هذا التعديل يحافظ على `POST /`، و`Authorization: Bearer <Firebase ID token>`، وبنية `events`، وقائمة `fcmTokens` الحالية. لا يغيّر طريقة إشعارات الويب: يظل `data` و`webpush.headers` موجودين، وتضاف إعدادات Android فقط.

## 1. استبدل دالة `push` الحالية بهذه الدالة

```js
async function push(ctx, uid, token, { title, body, tag, androidData = {} }) {
  const data = {
    title: String(title || "دفتر الديون"),
    body: String(body || ""),
    tag: String(tag || ""),
    url: "./",
  };
  for (const [k, v] of Object.entries(androidData || {})) {
    if (v != null) data[k] = String(v);
  }

  const r = await api(ctx, `https://fcm.googleapis.com/v1/projects/${ctx.pid}/messages:send`, {
    method: "POST",
    headers: authH(ctx),
    body: JSON.stringify({
      message: {
        token,
        data,
        android: {
          priority: "HIGH",
          notification: {
            title: data.title,
            body: data.body,
            channel_id: "debt-updates",
            sound: "default",
            tag: data.tag || "debt-update",
          },
        },
        webpush: { headers: { Urgency: "high", TTL: "86400" } },
      },
    }),
  });
  if (r.ok) return true;
  let dead = false;
  try {
    const e = (await r.json()).error || {};
    const code = (e.details || []).map((d) => d.errorCode).join(",");
    dead = code.includes("UNREGISTERED") || e.status === "NOT_FOUND" ||
      (e.status === "INVALID_ARGUMENT" && /registration token/i.test(e.message || ""));
  } catch {}
  if (dead) (ctx.dead[uid] = ctx.dead[uid] || []).push(token);
  return false;
}
```

## 2. أضف بيانات الحركة عند إرسال إشعار الحدث

داخل `handleNotify`، استبدل هذا السطر:

```js
sent += await notifyUsers(ctx, others, { title: "دفتر الديون", ...msg });
```

بهذا:

```js
sent += await notifyUsers(ctx, others, {
  title: "دفتر الديون",
  ...msg,
  androidData: {
    lid: e.lid,
    txId: e.txId,
    kind: e.kind,
    person: String(t.person || ""),
  },
});
```

## 3. إعدادات Cloudflare

- اترك Secret `FIREBASE_SA` كما هو دون تغيير.
- تأكد من وجود Cron Trigger يومي كما تريد لتشغيل `scheduled`؛ لا يغيّر هذا التعديل جدول التذكيرات.
- لا تضع ملف حساب الخدمة في المستودع أو التطبيق.

## 4. لماذا هذا التعديل؟

رسالة FCM الحالية ترسل `data` فقط. يضيف التعديل `android.notification` الخاص بمنصة Android، مع إبقاء `data` و`webpush` كما هما. تُرسل بيانات الدفتر والحركة كسلاسل نصية، ليتمكن التطبيق من استقبال حدث النقر عبر Capacitor Push Notifications.
