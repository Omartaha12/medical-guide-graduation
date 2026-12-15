import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_theme.dart';
import '../../core/utils/clinical_labels.dart';
import '../../shared/widgets/clinical_widgets.dart';
import 'provider_card_tile.dart';
import 'providers_controller.dart';

class ProvidersScreen extends StatefulWidget {
  const ProvidersScreen({
    super.key,
    required this.isArabic,
  });

  final bool isArabic;

  @override
  State<ProvidersScreen> createState() => _ProvidersScreenState();
}

class _ProvidersScreenState extends State<ProvidersScreen> {
  final TextEditingController _searchController = TextEditingController();

  static const List<String> _specialties = <String>[
    'All',
    'Cardiology',
    'Internal Medicine',
    'Pediatrics',
    'Gastroenterology',
    'Pulmonology',
    'Orthopedics',
    'Neurology',
    'ENT',
    'Dermatology',
    'Ophthalmology',
    'Psychiatry',
    'Emergency Medicine',
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      context.read<ProvidersController>().ensureInitialized(
            isArabic: widget.isArabic,
          );
    });
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isAr = widget.isArabic;
    final controller = context.watch<ProvidersController>();

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          _buildFiltersCard(controller, isAr),
          if (controller.errorMessage != null) ...<Widget>[
            const SizedBox(height: 12),
            ClinicalErrorBanner(message: controller.errorMessage!),
          ],
          const SizedBox(height: 12),
          Row(
            children: <Widget>[
              Text(
                isAr ? 'مقدمو الرعاية الطبية' : 'Healthcare Providers',
                style: const TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textMain,
                ),
              ),
              const Spacer(),
              ClinicalBadge(
                label: isAr
                    ? '${controller.providers.length} نتيجة'
                    : '${controller.providers.length} results',
                isMono: true,
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (controller.isLoading)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 32),
              child: Center(
                child: CircularProgressIndicator(color: AppTheme.primary),
              ),
            )
          else if (controller.providers.isEmpty)
            ClinicalCard(
              child: Column(
                children: <Widget>[
                  const Icon(
                    Icons.search_off_outlined,
                    size: 32,
                    color: AppTheme.textMuted,
                  ),
                  const SizedBox(height: 8),
                  Text(
                    isAr
                        ? 'لم يتم العثور على أطباء أو مستشفيات مطابقة للبحث.'
                        : 'No healthcare providers matched the selected filters.',
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      fontSize: 13,
                      color: AppTheme.textSecondary,
                    ),
                  ),
                ],
              ),
            )
          else
            ...controller.providers.map(
              (provider) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: ProviderCardTile(provider: provider, isArabic: isAr),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildFiltersCard(ProvidersController controller, bool isAr) {
    return ClinicalCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              Expanded(
                child: Text(
                  isAr
                      ? 'دليل الأطباء والمستشفيات'
                      : 'Egypt Doctors & Hospitals Directory',
                  style: const TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textMain,
                  ),
                ),
              ),
              OutlinedButton.icon(
                onPressed: controller.gpsLoading
                    ? null
                    : () => controller.detectGpsLocation(isArabic: isAr),
                style: OutlinedButton.styleFrom(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                ),
                icon: controller.gpsLoading
                    ? const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(
                        Icons.my_location,
                        size: 15,
                        color: AppTheme.primary,
                      ),
                label: Text(
                  isAr ? 'موقعي GPS' : 'Use GPS',
                  style: const TextStyle(
                    fontSize: 11.5,
                    color: AppTheme.primary,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),

          // Keyword Search Input
          TextField(
            controller: _searchController,
            textInputAction: TextInputAction.search,
            onSubmitted: (val) =>
                controller.updateSearchQuery(val, isArabic: isAr),
            decoration: InputDecoration(
              hintText: isAr
                  ? 'ابحث باسم الطبيب، العيادة، أو المنطقة...'
                  : 'Search doctor, hospital, or street...',
              hintStyle: const TextStyle(
                fontSize: 12.5,
                color: AppTheme.textMuted,
              ),
              prefixIcon: const Icon(Icons.search, size: 18),
              suffixIcon: _searchController.text.isNotEmpty
                  ? IconButton(
                      icon: const Icon(Icons.clear, size: 17),
                      onPressed: () {
                        _searchController.clear();
                        controller.updateSearchQuery('', isArabic: isAr);
                      },
                    )
                  : null,
            ),
          ),
          const SizedBox(height: 10),

          // Provider Type Filter + Emergency Toggle
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: <Widget>[
              ChoiceChip(
                label: Text(isAr ? 'الكل' : 'All',
                    style: const TextStyle(fontSize: 11.5)),
                selected: controller.providerType == 'all',
                selectedColor: AppTheme.primaryLight,
                onSelected: (_) =>
                    controller.setProviderType('all', isArabic: isAr),
              ),
              ChoiceChip(
                label: Text(isAr ? 'عيادات خاصة' : 'Clinics',
                    style: const TextStyle(fontSize: 11.5)),
                selected: controller.providerType == 'private_clinic',
                selectedColor: AppTheme.primaryLight,
                onSelected: (_) => controller.setProviderType(
                  'private_clinic',
                  isArabic: isAr,
                ),
              ),
              ChoiceChip(
                label: Text(isAr ? 'مستشفيات' : 'Hospitals',
                    style: const TextStyle(fontSize: 11.5)),
                selected: controller.providerType == 'hospital',
                selectedColor: AppTheme.primaryLight,
                onSelected: (_) =>
                    controller.setProviderType('hospital', isArabic: isAr),
              ),
              FilterChip(
                label: Text(isAr ? 'طوارئ' : 'ER Only',
                    style: const TextStyle(fontSize: 11.5)),
                selected: controller.emergencyOnly,
                selectedColor: AppTheme.crimsonBg,
                checkmarkColor: AppTheme.crimsonText,
                onSelected: (_) =>
                    controller.toggleEmergencyOnly(isArabic: isAr),
              ),
            ],
          ),
          const SizedBox(height: 10),

          // City Presets Horizontal Strip
          Text(
            isAr ? 'المدينة / خرائط حية:' : 'City / Live OSM Region:',
            style: const TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w600,
              color: AppTheme.textSecondary,
            ),
          ),
          const SizedBox(height: 6),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: <Widget>[
                Padding(
                  padding: const EdgeInsetsDirectional.only(end: 6),
                  child: ChoiceChip(
                    label: Text(isAr ? 'كل المدن' : 'All Cities',
                        style: const TextStyle(fontSize: 11.5)),
                    selected: controller.selectedCity == 'all' &&
                        !controller.hasCoordinates,
                    selectedColor: AppTheme.primaryLight,
                    onSelected: (_) =>
                        controller.selectCityPreset(null, isArabic: isAr),
                  ),
                ),
                ...QuickCityPreset.presets.map(
                  (preset) => Padding(
                    padding: const EdgeInsetsDirectional.only(end: 6),
                    child: ChoiceChip(
                      label: Text(
                        isAr ? preset.labelAr : preset.labelEn,
                        style: const TextStyle(fontSize: 11.5),
                      ),
                      selected: controller.selectedCity == preset.key,
                      selectedColor: AppTheme.primaryLight,
                      onSelected: (_) =>
                          controller.selectCityPreset(preset, isArabic: isAr),
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),

          // Specialty Filter Chips
          Text(
            isAr ? 'التخصص الطبي:' : 'Medical Specialty:',
            style: const TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w600,
              color: AppTheme.textSecondary,
            ),
          ),
          const SizedBox(height: 6),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: _specialties.map((spec) {
                final isSelected = controller.selectedSpecialty.toLowerCase() ==
                    spec.toLowerCase();
                final label = spec == 'All'
                    ? (isAr ? 'جميع التخصصات' : 'All Specialties')
                    : ClinicalLabels.translateSpecialty(spec, isArabic: isAr);

                return Padding(
                  padding: const EdgeInsetsDirectional.only(end: 6),
                  child: ChoiceChip(
                    label: Text(label, style: const TextStyle(fontSize: 11.5)),
                    selected: isSelected,
                    selectedColor: AppTheme.primaryLight,
                    onSelected: (_) =>
                        controller.selectSpecialty(spec, isArabic: isAr),
                  ),
                );
              }).toList(growable: false),
            ),
          ),
        ],
      ),
    );
  }
}
