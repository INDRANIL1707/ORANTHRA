#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "OranthraTelemetryComponent.generated.h"

// Experimental transform telemetry only. This component does not issue commands to hardware.
UCLASS(ClassGroup=(ORANTHRA), meta=(BlueprintSpawnableComponent))
class ORANTHRABRIDGE_API UOranthraTelemetryComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    UOranthraTelemetryComponent();
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="ORANTHRA") FString RunId = TEXT("unassigned");
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="ORANTHRA") FString OutputPath;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="ORANTHRA") bool bRecordEveryTick = false;
    UFUNCTION(BlueprintCallable, Category="ORANTHRA") bool WriteTransformRecord();
private:
    uint64 Sequence = 0;
};
