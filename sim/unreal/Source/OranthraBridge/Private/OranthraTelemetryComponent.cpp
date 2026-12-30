#include "OranthraTelemetryComponent.h"
#include "GameFramework/Actor.h"
#include "HAL/PlatformProcess.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"

UOranthraTelemetryComponent::UOranthraTelemetryComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
}
void UOranthraTelemetryComponent::BeginPlay()
{
    Super::BeginPlay();
}
void UOranthraTelemetryComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    if (bRecordEveryTick) { WriteTransformRecord(); }
}
bool UOranthraTelemetryComponent::WriteTransformRecord()
{
    AActor* Owner = GetOwner();
    if (!Owner || OutputPath.IsEmpty()) { return false; }
    const FTransform Xf = Owner->GetActorTransform();
    const FVector Pm = Xf.GetLocation() / 100.0; // UE world units are centimetres by convention; confirm project settings.
    const FQuat Q = Xf.GetRotation();
    TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
    ++Sequence;
    O->SetStringField(TEXT("schema_version"), TEXT("oranthra.observation.v0.2"));
    O->SetStringField(TEXT("run_id"), RunId);
    O->SetStringField(TEXT("source_id"), TEXT("unreal"));
    O->SetStringField(TEXT("device_id"), Owner->GetName());
    O->SetNumberField(TEXT("sequence"), static_cast<double>(Sequence));
    O->SetStringField(TEXT("clock_domain"), TEXT("unreal_game_time_seconds"));
    O->SetNumberField(TEXT("event_time_ns"), static_cast<double>(FMath::RoundToInt64(GetWorld()->GetTimeSeconds() * 1.0e9)));
    O->SetNumberField(TEXT("arrival_time_ns"), static_cast<double>(FPlatformTime::Seconds() * 1.0e9));
    O->SetNumberField(TEXT("time_uncertainty_ns"), 0.0); // unknown is not zero in a production clock contract; replace with measured mapping.
    O->SetStringField(TEXT("calibration_version"), TEXT("sim-transform-v0"));
    O->SetNumberField(TEXT("quality"), 1.0);
    O->SetStringField(TEXT("status"), TEXT("simulated"));
    TArray<TSharedPtr<FJsonValue>> Position;
    Position.Add(MakeShared<FJsonValueNumber>(Pm.X)); Position.Add(MakeShared<FJsonValueNumber>(Pm.Y)); Position.Add(MakeShared<FJsonValueNumber>(Pm.Z));
    TArray<TSharedPtr<FJsonValue>> Rotation;
    Rotation.Add(MakeShared<FJsonValueNumber>(Q.X)); Rotation.Add(MakeShared<FJsonValueNumber>(Q.Y)); Rotation.Add(MakeShared<FJsonValueNumber>(Q.Z)); Rotation.Add(MakeShared<FJsonValueNumber>(Q.W));
    TSharedPtr<FJsonObject> Pose = MakeShared<FJsonObject>();
    Pose->SetArrayField(TEXT("position_m"), Position); Pose->SetArrayField(TEXT("quaternion_xyzw"), Rotation); Pose->SetStringField(TEXT("coordinate_frame"), TEXT("unreal_world_m"));
    O->SetObjectField(TEXT("pose"), Pose);
    TArray<TSharedPtr<FJsonValue>> Empty; O->SetObjectField(TEXT("payload"), MakeShared<FJsonObject>());
    FString Line; TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Line);
    FJsonSerializer::Serialize(O.ToSharedRef(), Writer);
    return FFileHelper::SaveStringToFile(Line + TEXT("\n"), *FPaths::ConvertRelativePathToFull(OutputPath), FFileHelper::EEncodingOptions::ForceUTF8, &IFileManager::Get(), FILEWRITE_Append);
}
