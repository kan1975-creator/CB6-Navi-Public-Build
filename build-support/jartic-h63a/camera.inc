// CB6-JARTIC-SPEC-20261205: camera sampling, independent of GPS.
JNIEXPORT jdoubleArray JNICALL Java_app_organicmaps_sdk_Framework_nativeCb6JarticCamera(JNIEnv * env, jclass, jint width, jint height)
{
  if (width <= 0 || height <= 0) return nullptr;
  auto * f = frm();
  auto const c = f->PtoG(m2::PointD(width * 0.5, height * 0.5));
  auto const x = f->PtoG(m2::PointD(width * 0.5 + 1.0, height * 0.5));
  auto const left = f->PtoG(m2::PointD(width * 0.5 - std::lround(60.0 * df::VisualParams::Instance().GetVisualScale()), height * 0.5));
  double const rulerDistance = mercator::DistanceOnEarth(left, c);
  double const values[] = {mercator::YToLat(c.y), mercator::XToLon(c.x), x.x-c.x, x.y-c.y, rulerDistance};
  auto result = env->NewDoubleArray(5);
  if (result) env->SetDoubleArrayRegion(result, 0, 5, values);
  return result;
}
