import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../core/theme/app_theme.dart';
import '../../core/utils/clinical_labels.dart';
import '../../models/provider_model.dart';
import '../../shared/widgets/clinical_widgets.dart';

class ProviderCardTile extends StatelessWidget {
  const ProviderCardTile({
    super.key,
    required this.provider,
    required this.isArabic,
  });

  final ProviderModel provider;
  final bool isArabic;

  Future<void> _launchExternalUrl(BuildContext context, String rawUrl) async {
    final uri = Uri.tryParse(rawUrl);
    if (uri == null) return;
    final launched = await launchUrl(
      uri,
      mode: LaunchMode.externalApplication,
    );
    if (!launched && context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            isArabic
                ? 'تعذر فتح الرابط على هذا الجهاز.'
                : 'Unable to open external link on this device.',
          ),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final isClinic = provider.providerType == 'private_clinic';
    final specialtyLabel = ClinicalLabels.translateSpecialty(
      provider.specialty,
      isArabic: isArabic,
    );
    final cityLabel = ClinicalLabels.translateCity(
      provider.city,
      isArabic: isArabic,
    );
    final doctorDisplay = ClinicalLabels.formatDoctorDisplay(
      title: provider.doctorTitle,
      name: provider.doctorName,
      isArabic: isArabic,
    );

    return ClinicalCard(
      padding: const EdgeInsets.all(14),
      borderColor:
          provider.isEmergency ? AppTheme.crimsonBorder : AppTheme.border,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          // Top badges & rating
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Expanded(
                child: Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: <Widget>[
                    if (provider.isEmergency)
                      ClinicalBadge(
                        label: isArabic ? 'طوارئ 24 ساعة' : '24/7 ER',
                        backgroundColor: AppTheme.crimsonBg,
                        foregroundColor: AppTheme.crimsonText,
                        borderColor: AppTheme.crimsonBorder,
                        icon: Icons.emergency_outlined,
                      ),
                    ClinicalBadge(
                      label: isClinic
                          ? (isArabic ? 'عيادة خاصة' : 'Clinic')
                          : (isArabic ? 'مستشفى' : 'Hospital'),
                      backgroundColor: AppTheme.bgSubtle,
                      foregroundColor: AppTheme.textSecondary,
                      borderColor: AppTheme.border,
                      icon: isClinic
                          ? Icons.medical_services_outlined
                          : Icons.local_hospital_outlined,
                    ),
                    if (provider.fees != null && provider.fees! > 0)
                      ClinicalBadge(
                        label: isArabic
                            ? 'الكشف: ${provider.fees} ج.م'
                            : 'Fee: ${provider.fees} EGP',
                        backgroundColor: AppTheme.primaryLight,
                        foregroundColor: AppTheme.primaryHover,
                        borderColor: AppTheme.primaryBorder,
                        isMono: true,
                      ),
                    if (provider.isSample)
                      ClinicalBadge(
                        label: isArabic ? 'بيانات تجريبية' : 'Sample',
                        backgroundColor: AppTheme.amberBg,
                        foregroundColor: AppTheme.amberText,
                        borderColor: AppTheme.amberBorder,
                      )
                    else if (provider.source == 'live_osm')
                      ClinicalBadge(
                        label: isArabic ? 'خريطة حية' : 'Live OSM',
                        backgroundColor: AppTheme.emeraldBg,
                        foregroundColor: AppTheme.emeraldText,
                        borderColor: AppTheme.emeraldBorder,
                      )
                    else
                      ClinicalBadge(
                        label: isArabic ? 'موثّق' : 'Verified',
                        backgroundColor: AppTheme.emeraldBg,
                        foregroundColor: AppTheme.emeraldText,
                        borderColor: AppTheme.emeraldBorder,
                        icon: Icons.verified_outlined,
                      ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Row(
                mainAxisSize: MainAxisSize.min,
                children: <Widget>[
                  const Icon(
                    Icons.star_rounded,
                    size: 16,
                    color: AppTheme.amber,
                  ),
                  const SizedBox(width: 2),
                  Text(
                    provider.rating.toStringAsFixed(1),
                    style: AppTheme.monoStyle(
                      fontSize: 12,
                      color: AppTheme.textMain,
                    ),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 10),

          // Facility + Specialty + Doctor Name
          Text(
            provider.facilityName.isNotEmpty
                ? provider.facilityName
                : provider.doctorName,
            style: const TextStyle(
              fontSize: 14.5,
              fontWeight: FontWeight.w700,
              color: AppTheme.textMain,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            specialtyLabel,
            style: const TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w600,
              color: AppTheme.primary,
            ),
          ),
          if (doctorDisplay.isNotEmpty &&
              doctorDisplay != provider.facilityName) ...<Widget>[
            const SizedBox(height: 3),
            Text(
              doctorDisplay,
              style: const TextStyle(
                fontSize: 12.5,
                fontWeight: FontWeight.w500,
                color: AppTheme.textSecondary,
              ),
            ),
          ],

          if (provider.tagList.isNotEmpty) ...<Widget>[
            const SizedBox(height: 8),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: provider.tagList
                  .map(
                    (tag) => ClinicalBadge(
                      label: tag,
                      backgroundColor: AppTheme.bgPage,
                      foregroundColor: AppTheme.textSecondary,
                      borderColor: AppTheme.border,
                    ),
                  )
                  .toList(growable: false),
            ),
          ],

          if ((provider.reviewsHighlights ?? '').trim().isNotEmpty) ...<Widget>[
            const SizedBox(height: 8),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
              decoration: BoxDecoration(
                color: AppTheme.bgPage,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
                border: Border.all(color: AppTheme.border),
              ),
              child: Text(
                provider.reviewsHighlights!.trim(),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 11.5,
                  color: AppTheme.textSecondary,
                ),
              ),
            ),
          ],

          const SizedBox(height: 10),
          const Divider(height: 1, color: AppTheme.border),
          const SizedBox(height: 10),

          // Address & City
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              const Icon(
                Icons.location_on_outlined,
                size: 15,
                color: AppTheme.textMuted,
              ),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  cityLabel.isNotEmpty
                      ? '${provider.address} — $cityLabel'
                      : provider.address,
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppTheme.textSecondary,
                  ),
                ),
              ),
            ],
          ),

          if (provider.distanceKm != null) ...<Widget>[
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              decoration: BoxDecoration(
                color: AppTheme.bgSubtle,
                borderRadius: BorderRadius.circular(AppTheme.radiusSm),
              ),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: <Widget>[
                  Text(
                    '${provider.distanceKm!.toStringAsFixed(1)} km',
                    style: AppTheme.monoStyle(
                      fontSize: 11.5,
                      color: AppTheme.primaryHover,
                    ),
                  ),
                  if (provider.estimatedDriveMinutes != null)
                    Text(
                      isArabic
                          ? '~${provider.estimatedDriveMinutes} دقيقة'
                          : '~${provider.estimatedDriveMinutes} min drive',
                      style: const TextStyle(
                        fontSize: 11.5,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                ],
              ),
            ),
          ],

          const SizedBox(height: 12),

          // Actions: Call + Google Maps Directions
          Row(
            children: <Widget>[
              if (provider.phone.trim().isNotEmpty) ...<Widget>[
                Expanded(
                  child: FilledButton.icon(
                    onPressed: () =>
                        _launchExternalUrl(context, 'tel:${provider.phone}'),
                    icon: const Icon(Icons.phone_outlined, size: 15),
                    label: Text(
                      provider.phone,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 12),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
              ],
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () =>
                      _launchExternalUrl(context, provider.bestMapsUrl),
                  icon: const Icon(
                    Icons.directions_outlined,
                    size: 16,
                    color: AppTheme.primary,
                  ),
                  label: Text(
                    isArabic ? 'اتجاهات الخريطة' : 'Maps Directions',
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 12,
                      color: AppTheme.primary,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
