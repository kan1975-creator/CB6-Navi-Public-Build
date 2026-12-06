// CB6-JARTIC-SPEC-20261206: camera sampling, independent of GPS.
JNIEXPORT jdoubleArray JNICALL Java_app_organicmaps_sdk_Framework_nativeCb6JarticCamera(JNIEnv * env, jclass, jint width, jint height)
{
  if (width <= 0 || height <= 0) return nullptr;
  auto * f = frm();
  m2::PointD const center(width * 0.5, height * 0.5);
  auto const c = f->P3dtoG(center);
  auto const x = f->P3dtoG(center + m2::PointD(1, 0));
  auto const above = f->P3dtoG(center - m2::PointD(0, 1));
  auto const below = f->P3dtoG(center + m2::PointD(0, 1));
  double const horizontal = std::hypot(x.x - c.x, x.y - c.y);
  double const vertical = 0.5 * std::hypot(above.x - below.x, above.y - below.y);
  if (horizontal <= 0 || vertical <= 0) return nullptr;
  double const pitch = std::acos(std::min(1.0, horizontal / vertical)) * 180.0 / 3.141592653589793;
  // Preserve the planar measurements used by CoMaps RulerHelper.
  auto const left = f->PtoG(center - m2::PointD(std::lround(60.0 * df::VisualParams::Instance().GetVisualScale()), 0));
  double const rulerDistance = mercator::DistanceOnEarth(left, f->PtoG(center));
  double const values[] = {mercator::YToLat(c.y), mercator::XToLon(c.x), x.x-c.x, x.y-c.y, rulerDistance, pitch};
  auto result = env->NewDoubleArray(6);
  if (result) env->SetDoubleArrayRegion(result, 0, 6, values);
  return result;
}

// GUI-thread callback, independent of the standard viewport listener.
JNIEXPORT void JNICALL Java_app_organicmaps_sdk_Framework_nativeCb6JarticListener(JNIEnv * env, jclass, jobject listener)
{
  static jobject callback = nullptr;
  frm()->SetCb6JarticListener({});
  if (callback) env->DeleteGlobalRef(callback);
  callback = listener ? env->NewGlobalRef(listener) : nullptr;
  if (!callback) return;
  auto cls = env->GetObjectClass(callback);
  auto method = env->GetMethodID(cls, "run", "()V");
  env->DeleteLocalRef(cls);
  frm()->SetCb6JarticListener([method](ScreenBase const &) {
    if (callback) jni::GetEnv()->CallVoidMethod(callback, method);
  });
}
